# Second test firm (order 0148), Cowork 2026-12-23: Cedar Row Property Management Inc., of Eastmere. All invented.
import json, os
def em(n): return n.lower().replace(" ", ".").replace("é","e") + "@cedarrow.example"
T = {}
T["properties/buildings.xlsx"] = {
 "Buildings": [["Building ID","Name","Address","Units","Year built","Owner","Property manager"],
  ["B-01","Cedar Row Apartments","40 Cedar Row, Eastmere",12,1988,"O-201","Nadine Brooks"],
  ["B-02","The Foundry Lofts","7 Smelter Street, Eastmere",8,2009,"O-202","Marcus Oyelaran"],
  ["B-03","Harbour View Terrace","115 Pier Road, Larch Bay",10,1996,"O-203","Nadine Brooks"],
  ["B-04","Maplewood Court","22 Maplewood Avenue, Dunmore",6,1974,"O-204","Sophie Tremblay"],
  ["B-05","12 Mill Lane","12 Mill Lane, Eastmere",4,2015,"O-205","Marcus Oyelaran"]],
 "Sold": [["Building ID","Name","Sold","Buyer"],
  ["B-06","Orchard House",2024,"Larch Bay Housing Trust"],
  ["B-07","Station Street Duplex",2022,"Gareth Pike"]]}
T["properties/units.csv"] = [["Unit","Building","Bedrooms","Area (sq ft)","Monthly rent (CAD)","Status"],
 ["CR-101","B-01",1,620,1350,"Occupied"],["CR-102","B-01",2,840,1725,"Occupied"],["CR-201","B-01",1,620,1375,"Occupied"],
 ["CR-202","B-01",2,840,1750,"Vacant"],["CR-301","B-01",3,1080,2150,"Occupied"],
 ["FL-1A","B-02",1,710,1890,"Occupied"],["FL-1B","B-02",2,960,2380,"Occupied"],["FL-2A","B-02",1,710,1920,"Occupied"],
 ["FL-2B","B-02",2,960,2410,"Under renovation"],["FL-3A","B-02",2,1010,2600,"Occupied"],
 ["HV-01","B-03",2,880,1640,"Occupied"],["HV-02","B-03",2,880,1660,"Occupied"],["HV-05","B-03",3,1150,2050,"Occupied"],
 ["HV-07","B-03",1,600,1280,"Vacant"],["HV-10","B-03",3,1150,2090,"Occupied"],
 ["MC-1","B-04",2,790,1210,"Occupied"],["MC-2","B-04",2,790,1230,"Occupied"],["MC-4","B-04",3,980,1490,"Occupied"],
 ["MC-6","B-04",1,560,990,"Occupied"],
 ["ML-A","B-05",0,1400,3200,"Occupied"],["ML-B","B-05",0,900,2100,"Occupied"],["ML-C","B-05",0,1100,2500,"Vacant"]]
LEASES = [
 ["L-3101","CR-101","Ottilie Grant","2023-05-01","2026-04-30",1350,1350,"Active"],
 ["L-3102","CR-102","Desmond Achebe","2024-09-01","2026-08-31",1725,1725,"Active"],
 ["L-3104","CR-201","Hana Kobayashi","2025-02-01","2026-01-31",1375,1375,"Active"],
 ["L-3107","CR-301","Bartholomew Quinn","2022-07-01","2026-06-30",2150,2150,"Active"],
 ["L-3110","FL-1A","Imogen Vasquez","2025-06-01","2026-05-31",1890,1890,"Active"],
 ["L-3111","FL-1B","Rashid Al-Amin","2024-03-01","2026-02-28",2380,2380,"Notice given"],
 ["L-3113","FL-2A","Clémence Aubert","2025-08-01","2026-07-31",1920,1920,"Active"],
 ["L-3116","FL-3A","Thaddeus Novak","2023-11-01","2026-10-31",2600,2600,"Active"],
 ["L-3118","HV-01","Wilhelmina Storey","2021-04-01","2026-03-31",1640,1640,"Active"],
 ["L-3119","HV-02","Kwabena Mensah","2025-01-01","2025-12-31",1660,1660,"Month to month"],
 ["L-3121","HV-05","Rosalind Ferreira","2024-06-01","2026-05-31",2050,2050,"Active"],
 ["L-3124","HV-10","Emeric Lavoie","2025-10-01","2026-09-30",2090,2090,"Active"],
 ["L-3126","MC-1","Petra Lindholm","2020-09-01","2026-08-31",1210,1210,"Active"],
 ["L-3127","MC-2","Callum Reyes","2025-04-01","2026-03-31",1230,1230,"Active"],
 ["L-3129","MC-4","Yusuf Demir","2023-02-01","2026-01-31",1490,1490,"Notice given"],
 ["L-3130","MC-6","Agatha Brennan","2025-07-01","2026-06-30",990,990,"Active"],
 ["L-3132","ML-A","Tidewater Coffee Roasters","2022-01-01","2026-12-31",3200,6400,"Active"],
 ["L-3133","ML-B","Larkspur Physiotherapy","2024-05-01","2027-04-30",2100,4200,"Active"],
 ["L-3135","CR-202","Niamh Gallagher","2026-02-01","2027-01-31",1750,1750,"Pending start"],
 ["L-3136","HV-07","Florian Becker","2026-03-01","2027-02-28",1280,1280,"Pending start"]]
T["leases/lease_register.xlsx"] = {"Leases": [["Lease no","Unit","Tenant","Start","End","Rent (CAD)","Deposit (CAD)","Status"]] + LEASES}
def temail(name): 
    p = name.lower().replace("é","e").replace("-","").split()
    return (p[0][0] + p[-1] if len(p) == 2 else "office") + "@" + {"Tidewater Coffee Roasters":"tidewatercoffee.example","Larkspur Physiotherapy":"larkspurphysio.example"}.get(name, "mailbox.example")
T["leases/tenant_contacts.csv"] = [["Lease no","Tenant","Mobile","Email"]] + [[l[0], l[2], f"555-01{20+i:02d}", temail(l[2])] for i, l in enumerate(LEASES)]
WOH = ["WO no","Opened","Unit","Issue","Vendor","Cost (CAD)","Status","Closed"]
T["maintenance/work_orders_2025_H1.xlsx"] = {"Work orders": [WOH,
 ["WO-5502","2025-01-14","CR-201","No heat in bedroom radiator","Northlight Heating",310,"Closed","2025-01-15"],
 ["WO-5507","2025-02-03","HV-05","Leaking kitchen tap","Eastmere Plumbing Co.",185,"Closed","2025-02-05"],
 ["WO-5511","2025-03-19","FL-1B","Intercom not working","Brightline Electric",240,"Closed","2025-03-24"],
 ["WO-5516","2025-04-08","MC-4","Broken window latch","Dunmore Glass & Lock",95,"Closed","2025-04-10"],
 ["WO-5520","2025-05-27","CR-102","Dishwasher not draining","Eastmere Plumbing Co.",185,"Closed","2025-05-29"],
 ["WO-5524","2025-06-16","ML-A","Roof leak over the storage room","Summit Roofing",1840,"Closed","2025-07-02"]]}
T["maintenance/work_orders_2025_H2.xlsx"] = {"Work orders": [WOH,
 ["WO-5529","2025-07-09","HV-01","Balcony door off its track","Dunmore Glass & Lock",140,"Closed","2025-07-11"],
 ["WO-5533","2025-08-21","FL-3A","Air conditioner not cooling","Northlight Heating",420,"Closed","2025-08-25"],
 ["WO-5538","2025-09-12","MC-1","Mice in the kitchen","Shoreline Pest Control",260,"Closed","2025-09-26"],
 ["WO-5541","2025-10-06","CR-301","Noisy bathroom fan","Brightline Electric",130,"Closed","2025-10-08"],
 ["WO-5546","2025-11-03","FL-2B","Full renovation of kitchen and bathroom","Kestrel Renovations",18600,"In progress",""],
 ["WO-5549","2025-11-20","HV-10","Water heater leaking","Eastmere Plumbing Co.",1150,"Closed","2025-11-21"],
 ["WO-5553","2025-12-15","MC-6","Front door lock sticking","Dunmore Glass & Lock",95,"Open",""]]}
T["maintenance/work_orders_2026_01.csv"] = [WOH,
 ["WO-5556","2026-01-06","CR-101","Radiator valve leaking","Northlight Heating",210,"Closed","2026-01-07"],
 ["WO-5558","2026-01-13","HV-02","Smoke alarm chirping","Brightline Electric",60,"Closed","2026-01-13"],
 ["WO-5561","2026-01-20","ML-B","Snow slid off the roof onto the sign","Summit Roofing",780,"Open",""],
 ["WO-5563","2026-01-27","FL-1A","Garbage disposal jammed","Eastmere Plumbing Co.",185,"Open",""]]
T["maintenance/vendor_list.csv"] = [["Vendor","Trade","Contact","Phone","Vendor no"],
 ["Eastmere Plumbing Co.","Plumbing","Dale Hutchins","555-0161","V-11"],
 ["Northlight Heating","Heating and cooling","Greta Olsen","555-0162","V-12"],
 ["Brightline Electric","Electrical","Sanjay Patel","555-0163","V-14"],
 ["Dunmore Glass & Lock","Glazing and locksmith","Maureen Doyle","555-0164","V-15"],
 ["Summit Roofing","Roofing","Viktor Hale","555-0165","V-17"],
 ["Shoreline Pest Control","Pest control","Abena Owusu","555-0166","V-18"],
 ["Kestrel Renovations","General contractor","Luca Moretti","555-0167","V-20"],
 ["Clearpath Snow & Grounds","Snow removal and landscaping","Bea Fontaine","555-0168","V-21"]]
T["maintenance/inspection_log.csv"] = [["Unit","Inspected on","Inspector","Result","Next inspection"],
 ["CR-101","2025-04-14","Gideon Park","Pass","2026-04-14"],["CR-301","2025-04-14","Gideon Park","Pass with notes","2026-04-14"],
 ["FL-1A","2025-05-20","Gideon Park","Pass","2026-05-20"],["FL-3A","2025-05-20","Ines Carvalho","Pass","2026-05-20"],
 ["HV-01","2025-09-09","Ines Carvalho","Pass with notes","2026-09-09"],["HV-05","2025-09-09","Ines Carvalho","Fail","2025-10-09"],
 ["HV-05","2025-10-09","Ines Carvalho","Pass","2026-10-09"],["MC-1","2025-10-21","Gideon Park","Pass","2026-10-21"],
 ["ML-A","2025-11-18","Gideon Park","Pass","2026-11-18"]]
T["maintenance/appliance_inventory.xlsx"] = {"Appliances": [["Tag","Appliance","Unit","Brand","Installed","Warranty until"],
 ["AP-301","Refrigerator","CR-101","Norden",2021,"2026-03-15"],["AP-302","Stove","CR-101","Norden",2021,"2026-03-15"],
 ["AP-317","Dishwasher","CR-102","Halden",2023,"2028-06-01"],["AP-325","Water heater","HV-10","Thermix",2025,"2031-11-21"],
 ["AP-331","Air conditioner","FL-3A","Polarwind",2022,"2027-07-10"],["AP-338","Washer","FL-1B","Halden",2024,"2029-02-20"],
 ["AP-340","Dryer","FL-1B","Halden",2024,"2029-02-20"],["AP-352","Refrigerator","MC-4","Norden",2019,"2024-08-30"],
 ["AP-360","Range hood","HV-05","Brisa",2020,"2025-05-05"]]}
STAFF = [["Nadine Brooks","General Manager","555-0101","2012-03-05"],["Marcus Oyelaran","Senior Property Manager","555-0102","2015-08-17"],
 ["Sophie Tremblay","Property Manager","555-0103","2019-01-14"],["Gideon Park","Maintenance Supervisor","555-0104","2016-05-02"],
 ["Ines Carvalho","Building Inspector and Technician","555-0105","2020-10-19"],["Odette Fairweather","Leasing Agent","555-0106","2022-06-06"],
 ["Tobias Lindgren","Bookkeeper","555-0107","2018-11-26"],["Priscilla Nwosu","Office Administrator","555-0108","2021-02-08"],
 ["Rafael Dubois","Maintenance Technician","555-0109","2024-04-15"]]
T["staff/staff_list.csv"] = [["Name","Title","Mobile","Email","Hired"]] + [[n, t, m, em(n), h] for n, t, m, h in STAFF]
T["staff/on_call_rota_2026.csv"] = [["Week of","On call","Backup"],
 ["2026-01-05","Gideon Park","Rafael Dubois"],["2026-01-12","Rafael Dubois","Ines Carvalho"],["2026-01-19","Ines Carvalho","Gideon Park"],
 ["2026-01-26","Gideon Park","Rafael Dubois"],["2026-02-02","Rafael Dubois","Ines Carvalho"],["2026-02-09","Ines Carvalho","Gideon Park"],
 ["2026-02-16","Gideon Park","Ines Carvalho"],["2026-02-23","Rafael Dubois","Gideon Park"],["2026-03-02","Ines Carvalho","Rafael Dubois"],
 ["2026-03-09","Gideon Park","Rafael Dubois"]]
T["staff/certifications.csv"] = [["Name","Certificate","Issued","Valid until"],
 ["Gideon Park","Gas fitter (class B)","2023-09-12","2026-09-12"],["Ines Carvalho","Home inspector licence","2024-02-01","2027-02-01"],
 ["Rafael Dubois","Working at heights","2025-03-03","2028-03-03"],["Gideon Park","Working at heights","2025-03-03","2028-03-03"],
 ["Marcus Oyelaran","Property manager licence","2024-07-15","2026-07-15"],["Sophie Tremblay","Property manager licence","2025-01-20","2027-01-20"],
 ["Priscilla Nwosu","First aid and CPR","2025-06-11","2028-06-11"],["Odette Fairweather","Real estate salesperson licence","2024-11-04","2026-11-04"],
 ["Tobias Lindgren","Payroll compliance certificate","2023-05-29","none"]]
T["owners/owner_list.xlsx"] = {"Owners": [["Owner no","Owner","Contact","Building","Management fee (%)","Since"],
 ["O-201","Halvorsen Family Trust","Astrid Halvorsen","B-01",6,2012],["O-202","Foundry Lofts Holdings","Jerome Castellan","B-02",5.5,2016],
 ["O-203","Dr. Elaine Whitcombe","Elaine Whitcombe","B-03",7,2014],["O-204","Dunmore Housing Co-operative","Ruth Abernathy","B-04",4.5,2019],
 ["O-205","Mill Lane Partners","Conrad Yeo","B-05",6.5,2021]]}
CHARGES = [("Late rent fee","per month late",50,60),("Returned payment (NSF)","per item",45,50),("Key replacement","per key",25,30),
 ("Key fob replacement","per fob",60,75),("Lockout call, business hours","per call",40,45),("Lockout call, after hours","per call",120,140),
 ("Parking, surface stall","per month",55,60),("Parking, covered stall","per month",95,105),("Storage locker","per month",30,35),
 ("Pet fee","per month",25,30),("Application fee","per applicant",35,40),("Lease reassignment","per lease",150,175),
 ("Elevator booking for a move","per booking",75,80),("Carpet cleaning at move-out","per unit",180,195),("Unit cleaning at move-out","per hour",40,45),
 ("Garbage removal at move-out","per load",90,110),("Smoke alarm replacement (tampered)","per alarm",65,70),("Guest suite","per night",85,95),
 ("Party room booking","per evening",110,125),("Early termination","per cent of the remaining rent",20,25)]
T["finance/tenant_charges_2025.xlsx"] = {"Charges": [["Charge","Basis","Amount (CAD)"]] + [[c, b, x] for c, b, _, x in CHARGES]}
T["finance/rent_receipts_2025_12.xlsx"] = {"Receipts": [["Receipt","Lease","Month","Amount (CAD)","Received on","Method"],
 ["R-12-001","L-3101","December 2025",1350,"2025-12-01","Pre-authorized debit"],["R-12-004","L-3107","December 2025",2150,"2025-12-01","Pre-authorized debit"],
 ["R-12-009","L-3116","December 2025",2600,"2025-12-02","E-transfer"],["R-12-013","L-3119","December 2025",1660,"2025-12-05","Cheque"],
 ["R-12-017","L-3126","December 2025",1210,"2025-12-01","Pre-authorized debit"],["R-12-021","L-3129","December 2025",1490,"2025-12-09","E-transfer"],
 ["R-12-026","L-3132","December 2025",3200,"2025-12-01","Pre-authorized debit"],["R-12-030","L-3133","December 2025",2100,"2025-12-03","Cheque"]]}
RUN2 = {"L-3101":{"Rent (CAD)":1390},"L-3102":{"Status":"Notice given"},"L-3104":{"End":"2027-01-31"},"L-3107":{"Rent (CAD)":2215},
 "L-3110":{"Status":"Notice given"},"L-3111":{"Status":"Ended"},"L-3113":{"Deposit (CAD)":960},"L-3116":{"End":"2027-10-31"},
 "L-3118":{"Rent (CAD)":1690},"L-3119":{"Status":"Active"},"L-3121":{"End":"2027-05-31"},"L-3124":{"Deposit (CAD)":1045},
 "L-3126":{"Rent (CAD)":1245},"L-3127":{"Status":"Month to month"},"L-3129":{"Status":"Ended"},"L-3130":{"End":"2027-06-30"},
 "L-3132":{"Rent (CAD)":3360},"L-3133":{"Deposit (CAD)":2100},"L-3135":{"Status":"Active"},"L-3136":{"Start":"2026-04-01"}}
if __name__ == "__main__":
    out = os.path.dirname(os.path.abspath(__file__))
    json.dump(T, open(out + "/tables.json", "w", encoding="utf-8"), ensure_ascii=False, indent=1)
    json.dump({"about": "Between the two runs: one file changes (the lease register: one cell in each of its 20 rows), one file is removed, one file is added (documents_run2.txt). Everything else is byte-identical.",
      "changed": {"leases/lease_register.xlsx": {"Leases": RUN2}}, "removed": ["meetings/2025-02-12_owners_call.md"]},
      open(out + "/run2.json", "w", encoding="utf-8"), ensure_ascii=False, indent=1)
    print(len(T), "tables;", sum(len(v) - 1 if isinstance(v, list) else sum(len(r) - 1 for r in v.values()) for v in T.values()), "rows")
    phones = [c for v in T.values() for rows in (v.values() if isinstance(v, dict) else [v]) for r in rows for c in r if isinstance(c, str) and c.startswith("555-")]
    assert len(phones) == len(set(phones)), "phone reused"
    print(T["leases/tenant_contacts.csv"][1:4])
