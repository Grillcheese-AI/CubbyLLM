// Step 2 and 3 of order 0133: each sense and learning panel is added by the taker of the order it shows.

const SENSES = [
  { name: "The eye", orders: "0096, 0110, 0125, 0129", what: "Drop a video and watch it: the frames' change, the spike raster and the cuts, with the grilly2 encoder and the card's decoder when on." },
  { name: "The ear", orders: "0098, 0131", what: "Drop audio for the transcript and the hearing cortex's rasters per cell type; a pangram button runs 0131's read on the stored readings." },
  { name: "The text SNN", orders: "0097", what: "The typed message's spikes." },
];
const LEARNING = [
  { name: "Naps and the inner voice", orders: "0132", what: "The naps, the practice and the monologue's log." },
  { name: "The danger map", orders: "0130", what: "The stress load, adrenaline, CRH and ACTH, and what Cubby learned to fear." },
  { name: "Gap keys", orders: "0126", what: "The refusals keyed by their form." },
  { name: "The striatum", orders: "0127", what: "Its expectations, and each outcome's surprise." },
];

export function Slots({ which }: { which: "senses" | "learning" }) {
  return (
    <main className="pages slots">
      <SlotCards items={which === "senses" ? SENSES : LEARNING} />
    </main>
  );
}

/** The slots still empty (a built panel leaves its slot out; ``skip``: its orders). */
export function SlotCards({ items, skip = [] }: { items: typeof SENSES; skip?: string[] }) {
  return (
    <>
      {items.filter((s) => !skip.includes(s.orders)).map((s) => (
        <section key={s.name} className="panel slot">
          <div className="panel-head">
            <h2>{s.name}</h2>
            <span className="chip">order {s.orders}</span>
          </div>
          <p>{s.what}</p>
          <p className="hint">Not in the Lab yet: the taker of {s.orders.includes(",") ? "these orders" : "this order"} adds the panel.</p>
        </section>
      ))}
    </>
  );
}

export { LEARNING };
