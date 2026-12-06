/**
 * rss.xml - napi evangélium/olvasmányok hírcsatorna (lásd a SEO-terv
 * "RSS és egyéb behozó csatornák" szakaszát). Statikus build-időben
 * generált feed, a mai naptól a következő 30 napra - nem a teljes
 * ablakra, mert egy RSS-olvasó nem "archívumnak", hanem friss
 * tartalomnak várja a feedet.
 *
 * Minden item az ELSŐ celebration olvasmányrészeit adja TELJES, kinyitott
 * HTML-ként (a `content` mező - content:encoded -, nem a `description`,
 * mert az utóbbi plain textnek számít sok olvasóban és az ágyazott HTML
 * ott félreescapelődne): ugyanaz a `Tetel` komponens, `elonezetMod`-dal,
 * `<summary>`/kinyithatóság nélkül, mint a napi címlap előnézete, csak
 * nem `<details>`-be csukva - lásd a terv RSS-Döntését. A `description`
 * egy rövid, sima szöveges összefoglaló marad (visszaesési lehetőség a
 * content:encoded-et nem ismerő olvasóknak).
 *
 * Ha a napnak több ünneplése is van (nem ritka), a többit NEM írjuk ki
 * teljes szöveggel (szétforgácsolná az itemet), csak egy rövid,
 * linkelt felsorolással a content végén.
 */
import rss from "@astrojs/rss";
import type { APIContext } from "astro";
import { experimental_AstroContainer as AstroContainer } from "astro/container";
import Tetel from "../components/Tetel.astro";
import { addNap, datumIso, parseIso } from "../lib/datum";
import { magyarDatum, nagyKezdobetu } from "../lib/format";
import { szinSzoveg } from "../lib/liturgikus";
import { olvasmanyHelyekTomoren, olvasmanyokReszek } from "../lib/parts";
import { unneplesSlugok } from "../lib/unnep";
import { maBuildkor, napAdat } from "../data/batyu";

const FEED_HOSSZA_NAP = 30;

export async function GET(context: APIContext) {
  const base = import.meta.env.BASE_URL;
  const ma = maBuildkor();
  const container = await AstroContainer.create();

  const napok = Array.from({ length: FEED_HOSSZA_NAP }, (_, i) => datumIso(addNap(ma, i)))
    .map((iso) => napAdat(iso))
    .filter((nap) => nap !== undefined);

  const items = await Promise.all(
    napok.map(async (nap) => {
      const elsoCel = nap.celebration[0];
      const szin = szinSzoveg(elsoCel.colorText);
      const olvHelyek = olvasmanyHelyekTomoren(elsoCel.parts).replace(/ v\. /g, " vagy ");

      const reszek = olvasmanyokReszek(elsoCel.parts);
      const torzsDarabok = await Promise.all(
        reszek.map((p) => container.renderToString(Tetel, { props: { part: p, elonezetMod: true } })),
      );

      const tobbiUnneples = unneplesSlugok(nap).slice(1);
      const tovabbiHtml = tobbiUnneples.length
        ? `<p>További ünneplés ezen a napon: ${tobbiUnneples
            .map(
              ({ celebration: c, slug }) =>
                `<a href="${base}${nap.date.ISO}/${slug ? `${slug}/` : ""}">${c.name}</a>`,
            )
            .join(", ")}</p>`
        : "";

      return {
        title: `${magyarDatum(nap.date.ISO)} – ${nagyKezdobetu(elsoCel.title)}${szin ? ` (${szin})` : ""}`,
        pubDate: parseIso(nap.date.ISO),
        link: `${base}${nap.date.ISO}/`,
        description: olvHelyek || undefined,
        content: torzsDarabok.join("") + tovabbiHtml,
      };
    }),
  );

  return rss({
    title: "Napi Lelki Batyú - napi evangélium és olvasmányok",
    description:
      "Ingyenes, nyílt forráskódú katolikus igenaptár: napi evangélium, olvasmányok és szentmise-szövegek minden napra.",
    // A csatorna <link>-je a site-ot NYERSEN, a base nélkül írná ki -
    // ezért itt a base-szel ellátott URL-t adjuk át; az item.link-ek
    // (fentebb, "/"-lel kezdődő abszolút útvonalak) emiatt nem
    // duplázódnak, mert egy "/"-lel kezdődő útvonal feloldásakor a bázis
    // URL útvonal-része figyelmen kívül marad, csak az origin számít.
    site: new URL(base, context.site),
    items,
    customData: "<language>hu-hu</language>",
  });
}
