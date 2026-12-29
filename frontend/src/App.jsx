import { useEffect, useState } from "react";
import { BrowserRouter, Link, Route, Routes, useParams } from "react-router-dom";

const API = (import.meta.env.VITE_API_URL || "http://localhost:8000") + "/api/restaurants/";

const card = "block rounded-2xl border border-slate-200 bg-white p-4 shadow-sm dark:border-slate-700 dark:bg-slate-800";
const input = "w-full rounded-lg border border-slate-300 bg-white px-3 py-2 dark:border-slate-600 dark:bg-slate-800";
const button = "rounded-lg bg-pink-600 px-4 py-2 font-semibold text-white hover:bg-pink-700";
const heading = "mt-8 mb-3 text-lg font-semibold";

async function api(path = "", method = "GET", body) {
  const res = await fetch(API + path, {
    method,
    headers: { "Content-Type": "application/json" },
    body: body && JSON.stringify(body),
  });
  const data = await res.json().catch(() => null);
  if (!res.ok) throw new Error(data ? JSON.stringify(data) : res.statusText);
  return data;
}

function ComeBack({ value }) {
  return (
    <select name="come_back" defaultValue={value} aria-label="Come back?" className={input}>
      <option value="">Come back?</option>
      <option value="yes">Yes!</option>
      <option value="maybe">Maybe</option>
      <option value="no">No!</option>
    </select>
  );
}

function Home({ places, submit }) {
  return (
    <>
      <div className="space-y-3">
        {places.map((p) => (
          <Link key={p.id} to={`/place/${p.id}`} className={`${card} hover:border-pink-400`}>
            <div className="flex items-baseline justify-between gap-3">
              <b>{p.name}</b>
              <span className="text-2xl font-bold">{p.score ?? "–"}</span>
            </div>
            <p className="text-sm text-slate-500 dark:text-slate-400">{p.visit_count} visits</p>
          </Link>
        ))}
        {places.length === 0 && <p>No places yet. Add your first one below.</p>}
      </div>

      <h2 className={heading}>Add a place</h2>
      <form onSubmit={submit("", "POST")} className="space-y-3">
        <input name="name" placeholder="Place name" required className={input} />
        <ComeBack />
        <button className={button}>Add place</button>
      </form>
    </>
  );
}

function Place({ places, submit }) {
  const { id } = useParams();
  const p = places.find((x) => x.id === Number(id));
  if (!p) return <p>Place not found.</p>;

  return (
    <div key={p.id}>
      <h2 className="text-2xl font-bold">{p.name}</h2>
      <p className="mb-4 text-slate-500 dark:text-slate-400">
        Score {p.score ?? "–"} · {p.visit_count} visits
      </p>

      <div className="space-y-3">
        {p.dishes.map((d) => (
          <div key={d.name} className={card}>
            <b>{d.name}</b>
            <div className="mt-1 flex justify-between text-sm">
              <span className="text-blue-600 dark:text-blue-400">Ralph {d.ratings.Ralph ?? "–"}</span>
              <span className="text-pink-600 dark:text-pink-400">Simone {d.ratings.Simone ?? "–"}</span>
            </div>
          </div>
        ))}
      </div>

      <h3 className={heading}>Rate a dish</h3>
      <form onSubmit={submit(`${p.id}/ratings/`, "POST")} className="space-y-3">
        <input name="dish" placeholder="Dish" required className={input} />
        <select name="member" aria-label="Who" className={input}>
          <option>Ralph</option>
          <option>Simone</option>
        </select>
        <input name="score" type="number" min="1" max="10" step="0.1" placeholder="1–10" required className={input} />
        <button className={button}>Save rating</button>
      </form>

      <h3 className={heading}>Log a visit</h3>
      <form onSubmit={submit(`${p.id}/visits/`, "POST")} className="space-y-3">
        <input name="visited_on" type="date" aria-label="Visit date" required className={input} />
        <button className={button}>Log visit</button>
      </form>

      <h3 className={heading}>Notes</h3>
      <form onSubmit={submit(`${p.id}/`, "PATCH")} className="space-y-3">
        <textarea name="notes" defaultValue={p.notes} aria-label="Notes" rows="3" className={input} />
        <ComeBack value={p.come_back} />
        <button className={button}>Save notes</button>
      </form>
    </div>
  );
}

export default function App() {
  const [places, setPlaces] = useState(null);
  const [error, setError] = useState("");

  const load = () => api().then(setPlaces).catch((e) => setError(e.message));
  useEffect(() => { load(); }, []);

  const submit = (path, method) => async (e) => {
    e.preventDefault();
    const form = e.currentTarget;
    try {
      await api(path, method, Object.fromEntries(new FormData(form)));
      if (method === "POST") form.reset();
      setError("");
      await load();
    } catch (err) {
      setError(err.message);
    }
  };

  return (
    <BrowserRouter>
      <div className="min-h-screen bg-slate-50 text-slate-900 dark:bg-slate-900 dark:text-slate-100">
        <main className="mx-auto max-w-xl p-4 pb-12">
          <h1 className="mb-6 text-3xl font-bold">
            <Link to="/">Kilig Diaries</Link>
          </h1>
          {error && <p role="alert" className="mb-4 rounded-lg bg-red-100 p-3 text-red-800">{error}</p>}
          {!places ? <p>Loading…</p> : (
            <Routes>
              <Route path="/" element={<Home places={places} submit={submit} />} />
              <Route path="/place/:id" element={<Place places={places} submit={submit} />} />
            </Routes>
          )}
        </main>
      </div>
    </BrowserRouter>
  );
}