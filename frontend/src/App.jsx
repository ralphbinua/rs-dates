import { useEffect, useState } from "react";

const API = (import.meta.env.DEV ? "http://localhost:8000" : "") + "/api/restaurants/";
const input = "w-full rounded-lg border border-pink-300 bg-white px-3 py-2";
const button = "rounded-lg bg-pink-600 px-4 py-2 font-semibold text-white disabled:opacity-50";

const tags = {
  ralph: ["Ralph"],
  simone: ["Simone"],
  shared: ["Ralph", "Simone"],
};
const tagColor = { Ralph: "bg-sky-100 text-sky-800", Simone: "bg-pink-100 text-pink-800" };

async function post(path, body) {
  const res = await fetch(API + path, {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify(body),
  });
  if (!res.ok) {
    const data = await res.json().catch(() => null);
    throw new Error(data?.error ?? data?.name?.[0] ?? `Error ${res.status}`);
  }
}

function AddForm({ path, placeholder, label, onAdded, choose }) {
  const [name, setName] = useState("");
  const [orderedBy, setOrderedBy] = useState("");
  const [error, setError] = useState("");
  const [saving, setSaving] = useState(false);

  const submit = async (e) => {
    e.preventDefault();
    if (saving) return;
    setSaving(true);
    setError("");
    try {
      await post(path, choose ? { name, ordered_by: orderedBy } : { name });
      setName("");
      setOrderedBy("");
      await onAdded();
    } catch (err) {
      setError(err.message);
    } finally {
      setSaving(false);
    }
  };

  return (
    <form onSubmit={submit} className="space-y-2">
      <input value={name} onChange={(e) => setName(e.target.value)} placeholder={placeholder}
        aria-label={placeholder} required className={input} />
      {choose && (
        <fieldset className="flex gap-4">
          <legend className="sr-only">Who ordered it?</legend>
          {Object.keys(tags).map((v) => (
            <label key={v} className="flex items-center gap-1 capitalize">
              <input type="radio" name={`who-${path}`} value={v} required
                checked={orderedBy === v} onChange={() => setOrderedBy(v)} />
              {v}
            </label>
          ))}
        </fieldset>
      )}
      <button disabled={saving} className={`${button} w-full`}>{saving ? "Adding…" : label}</button>
      {error && <p role="alert" className="text-red-700">{error}</p>}
    </form>
  );
}

export default function App() {
  const [places, setPlaces] = useState(null);
  const [openId, setOpenId] = useState(null);
  const [error, setError] = useState("");

  const load = async () => {
    try {
      const res = await fetch(API);
      if (!res.ok) throw new Error();
      setPlaces(await res.json());
      setError("");
    } catch {
      setError("Can't load restaurants.");
    }
  };

  useEffect(() => { load(); }, []);

  return (
    <main className="mx-auto max-w-xl p-5">
      <h1 className="mb-6 text-center text-3xl font-bold">Kilig Diaries</h1>
      {error && <p role="alert" className="text-red-700">{error}</p>}
      {places?.length === 0 && <p>No places yet. Add your first one below.</p>}

      <ul className="space-y-2">
        {places?.map((p) => (
          <li key={p.id} className="rounded-lg border border-pink-200 bg-white p-3">
            <button onClick={() => setOpenId(openId === p.id ? null : p.id)}
              aria-expanded={openId === p.id} className="w-full text-left font-semibold">
              {p.name} {openId === p.id ? "▾" : "▸"}
            </button>
            {openId === p.id && (
              <div className="mt-3 space-y-3">
                <h2 className="text-sm font-bold">FOOD ORDERED</h2>
                {p.dishes.length === 0 ? <p>No food yet.</p> : (
                  <ul className="divide-y divide-pink-100">
                    {p.dishes.map((d) => (
                      <li key={d.name} className="flex items-center justify-between py-2">
                        <span>{d.name}</span>
                        <span className="flex w-24 flex-col gap-1 text-center text-sm">
                          {tags[d.ordered_by]?.map((who) => (
                            <span key={who} className={`rounded-full ${tagColor[who]}`}>{who}</span>
                          ))}
                        </span>
                      </li>
                    ))}
                  </ul>
                )}
                <AddForm path={`${p.id}/dishes/`} placeholder="Food name" label="Add food"
                  onAdded={load} choose />
              </div>
            )}
          </li>
        ))}
      </ul>

      <div className="mt-6">
        <AddForm path="" placeholder="Restaurant name" label="Add restaurant" onAdded={load} />
      </div>
    </main>
  );
}