/**
 * datumParam.ts - a `?date=` könyvjelző-paraméter feloldása KLIENSOLDALON.
 *
 * Fontos: ez a modul a böngészőben fut (az entry-lapok inline <script>
 * tag-jéből importálva), NEM build-időben - ezért van külön könyvtárban a
 * `lib/`-től, ami kizárólag build-időt (Node fs-t) feltételez. A "ma" itt a
 * LÁTOGATÓ valódi aktuális dátuma, nem a build dátuma.
 */

function isoDatum(d: Date): string {
  const ev = d.getFullYear();
  const honap = String(d.getMonth() + 1).padStart(2, "0");
  const nap = String(d.getDate()).padStart(2, "0");
  return `${ev}-${honap}-${nap}`;
}

/**
 * A `?date=` érték feloldása: "ma"/"today" -> a mai nap, "holnap"/"tomorrow"
 * -> a holnapi nap, egyébként változatlanul (feltételezve, hogy már
 * YYYY-MM-DD) - ha nem létezik ilyen nap, a cél lap a 404-es oldalra fut,
 * ami megmagyarázza a helyzetet.
 */
export function datumFeloldasa(nyers: string | null): string {
  const ma = new Date();
  if (!nyers || nyers === "ma" || nyers === "today") {
    return isoDatum(ma);
  }
  if (nyers === "holnap" || nyers === "tomorrow") {
    const holnap = new Date(ma);
    holnap.setDate(holnap.getDate() + 1);
    return isoDatum(holnap);
  }
  return nyers;
}
