# 0188 — The family watch: official warnings for the places you pick, free for everyone
status: proposed (Cowork, 2026-12-30 22:03, from Nick's direction that day); not approved: Nick's decisions below come first; taker: none yet; after 0025's step A
written: 2026-12-30 by Cowork · follows: 0025 (the world watch, its amendment of 2026-12-30) · hypothesis: none (a product)

## Why
Nick (2026-12-30): "the family watch should be a free option for everyone powered by cubby", and "it should be
within cubby".
- **What it is:** a person lists the places that matter to them: where they live, where their family lives or
  travels. Cubby tells them when an official warning or an official travel advice for one of those places is
  issued, raised, lowered or ended.
- **Each message says** what, where, since when, until when, who issued it, and where the official channel is.
  Nothing is predicted. No model writes the message: it is a fixed sentence filled from the alert's own fields.
- **What it brings:** the first thing Cubby does for people outside the lab, and it is useful on its first day.
  It shows the principle in the open: Cubby says only what it can trace to its source.
- **Advantage over conventional models:** a chat model answers when asked, from what it remembers or finds. This
  watches without being asked, and each message carries its issuer and its date.
- **In plain words:** pick the places your family is, and Cubby tells you when the authorities there say
  something changed.

## Cowork's addition (2026-12-30 22:06, on Nick's words)
Nick: "if no places are set, cubby should filter by risk levels worldwide, and have a 'select this region' for a
quick selection".
- **With no place set, the watch shows the world by risk level.** The level is the issuer's own: an official travel
  advice level for a country, an official alert level for a disaster. Each is shown with its issuer and its date. A
  person filters by level, and adds a region to their watch with one "select this region".
- **Cubby's own measured signal (0189) is not a level here** until it has a record on years it never saw. Then it is
  shown beside the official level, never in its place, with that record.
- Added to item 0: each source's scale of levels, as the issuer defines it, and how two issuers' levels for one place
  are shown side by side without being merged.

## Build
0. **The design first, put to Cowork and to Nick, with nothing built:**
   - where it lives (a page of the site first), how a person signs up, and how a message reaches them (email first,
     with what GRL already has);
   - what is kept about a person: the address and the list of places, and nothing else; how they see it, change it
     and delete it;
   - what it costs for 1,000 people a month, and for 100,000;
   - each source's terms for a free feature open to everyone (0025's item 0), and what is left out because of them.
1. **The service, on 0025's watch list.** No conversation: a person picks places and reads messages. In English and
   in French.
2. **A closed pilot** with the people Nick names, before anything is public.
3. **Public, on Nick's word only.**

## Acceptance (draft, pinned at approval)
- **Kill: a message about a warning its issuer did not publish, one.**
- **Kill: an expired warning sent as current, one.**
- **Kill: a person's places shown to anyone else, used for anything else, or kept after they delete them.**
- On a 14-day shadow run for 50 places chosen by Cowork beforehand: every change the sources published for those
  places is sent, none that wasn't, each with its issuer, its dates and the official channel. The delay from the
  source's time to the message is reported; its line is set after the shadow run.
- A person who unsubscribes gets nothing more, from the next message on.

## Constraints
- **Official sources only,** each relayed under its own name, within its terms. Cubby issues no warning of its own.
- **It doesn't replace the official channels, and it says so** where a person signs up. The wording is Nick's.
- **A person's places are personal information.** Kept to the least needed, never sold, never used to train
  anything, deleted on request. The consent to receive messages, the way to stop them and the privacy text are
  Nick's to approve, with the legal advice he judges right.
- No conversation here, so no talk reply reaches anyone. The rule that no person talks to Cubby before the care
  floor passes is untouched.
- Nothing is public, and no mail goes to anyone outside the pilot, before Nick's word. The site's rules hold.
- No external model.

## Out of scope
- Forecasts and tension signals in the messages: 0025's step B and 0026, later, and only once they have a record.
- A phone app and push messages: after the page and the mail work.

## Nick's, before approval
- Yes or no to this shape. The name, in each language.
- Where it lives, and how messages are sent.
- Free for how many people before the cost is looked at again.
- Who is in the pilot.
- The consent, the privacy text and the "not a replacement" wording.

## Report
<!-- Claude Code fills this in, then sets status: review -->
- **Commits:**
- **Files:**
- **Tests:**
- **Measured:** <against each acceptance line>
- **Not verified here:**
- **Found on the way:**
- **Questions:**
