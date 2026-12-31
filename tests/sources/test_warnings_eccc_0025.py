"""Order 0025 step A: Environment Canada's CAP files read as statements, one an area, as issued."""
from cubbyllm.sources.warnings import eccc

CAP = """<?xml version='1.0' encoding='UTF-8' standalone='no'?>
<alert xmlns="urn:oasis:names:tc:emergency:cap:1.2">
<identifier>urn:oid:2.49.0.1.124.0000000001.2026</identifier><sender>cap-pac@canada.ca</sender>
<sent>2026-12-31T08:24:00-00:00</sent><status>Actual</status><msgType>{mt}</msgType>
{infos}
</alert>"""
INFO = """<info><language>{lang}</language><event>{event}</event>
<eventCode><valueName>profile:CAP-CP:Event:0.4</valueName><value>rainfall</value></eventCode><urgency>{urg}</urgency><severity>Moderate</severity>
<effective>2026-12-31T08:24:00-00:00</effective><expires>2026-12-31T20:00:00-00:00</expires>
<senderName>Environment Canada</senderName><headline>{head}</headline><web>{web}</web>
<parameter><valueName>layer:EC-MSC-SMC:1.0:Alert_Type</valueName><value>warning</value></parameter>
<parameter><valueName>layer:EC-MSC-SMC:1.0:Alert_Location_Status</valueName><value>{status}</value></parameter>
<parameter><valueName>layer:EC-MSC-SMC:1.1:Colour</valueName><value>{colour}</value></parameter>
<parameter><valueName>layer:EC-MSC-SMC:1.1:Previous_Colour</valueName><value>{prev}</value></parameter>
<area><areaDesc>{area}</areaDesc><polygon>46.0,-71.0 46.0,-70.0 47.0,-70.0 46.0,-71.0</polygon>
<geocode><valueName>layer:EC-MSC-SMC:1.0:CLC</valueName><value>{clc}</value></geocode></area></info>"""


FR = {"yellow": "jaune", "orange": "orange", "red": "rouge", "": ""}     # each language's info names its own colour


def cap(mt="Update", status="active", colour="yellow", prev="yellow", urg="Future", areas=(("Lévis", "024100"),)):
    infos = []
    for area, clc in areas:
        for lang, event, head, web, c, p in (
                ("en-CA", "rainfall", f"{colour} warning - rainfall - in effect", "https://weather.gc.ca/", colour, prev),
                ("fr-CA", "pluie", f"avertissement {FR[colour]} - pluie - en vigueur", "https://meteo.gc.ca/", FR[colour],
                 FR[prev])):
            infos.append(INFO.format(lang=lang, event=event, urg=urg, head=head, web=web, status=status, colour=c,
                                     prev=p, area=area, clc=clc))
    return CAP.format(mt=mt, infos="\n".join(infos)).encode("utf-8")


def test_one_statement_an_area_with_both_languages_as_issued():
    st = eccc.parse(cap(areas=(("Lévis", "024100"), ("Québec", "024200"))))
    assert [s["area"]["codes"] for s in st] == [["024100"], ["024200"]]    # the event's name differs by language
    s = st[0]
    assert s["issuer"] == "eccc" and s["kind"] == "weather_alert" and s["hazard"] == "rainfall"
    assert s["headline"] == {"en": "yellow warning - rainfall - in effect", "fr": "avertissement jaune - pluie - en vigueur"}
    assert s["area"]["names"] == {"en": "Lévis", "fr": "Lévis"}
    assert s["area"]["polygons"] == [[[46.0, -71.0], [46.0, -70.0], [47.0, -70.0], [46.0, -71.0]]]
    assert s["version"] == "2026-12-31T08:24:00+00:00" and s["expires"] == "2026-12-31T20:00:00+00:00"
    assert s["level"] == 1 and s["level_name"] == "yellow" and s["ended"] is False
    assert s["url"] == {"en": "https://weather.gc.ca/", "fr": "https://meteo.gc.ca/"}


def test_the_change_is_the_issuers_own():
    assert eccc.parse(cap(mt="Alert"))[0]["change"] == "issued"
    assert eccc.parse(cap(colour="orange", prev="yellow"))[0]["change"] == "raised"
    assert eccc.parse(cap(colour="yellow", prev="red"))[0]["change"] == "lowered"
    assert eccc.parse(cap())[0]["change"] == "updated"
    ended = eccc.parse(cap(status="ended", urg="Past"))[0]
    assert ended["change"] == "ended" and ended["ended"] is True
    assert eccc.parse(cap(mt="Cancel"))[0]["change"] == "ended"


def test_a_statement_without_a_colour_has_no_level():
    s = eccc.parse(cap(colour="", prev=""))[0]
    assert s["level"] is None and s["level_name"] is None and s["change"] == "updated"


def test_the_listing_gives_the_hours_since_the_last_read():
    page = '<a href="?C=N;O=D">Name</a><a href="07/">07/</a><a href="08/">08/</a><a href="09/">09/</a>'
    assert eccc.folders(page, r"\d\d") == ["07", "08", "09"]
    files = '<a href="T_WWCN16_C_CWHX_202612310824_1.cap">x</a><a href="?C=M">m</a>'
    assert eccc.folders(files, r"[^\"/?]+\.cap") == ["T_WWCN16_C_CWHX_202612310824_1.cap"]
