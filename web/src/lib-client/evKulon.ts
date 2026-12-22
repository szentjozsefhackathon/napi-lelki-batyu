/**
 * evKulon.ts - a direktórium-kártya dátumának évszáma KLIENSOLDALON.
 *
 * A kártya dátuma mindkét változatban megvan a HTML-ben:
 *   <span class="ev-kulon" data-ev-kulon="2027">
 *     <span class="ev-nelkul">Január 2.</span><span class="ev-val">2027. január 2.</span>
 *   </span>
 * Ha a nap a böngésző idei évében van, a `ev-nelkul-mod` osztály kerül rá, és a
 * CSS (kartya-blokk.css) az évszám nélküli változatot mutatja. Így nem függ a
 * build évétől, hogy kiírjuk-e az évszámot. Évszám nélkül a böngésző nem
 * kap hibát, mert a teljes változat az alapértelmezett.
 */
import { datumFeloldasa } from "./datumParam";

export function frissitEvKulon(gyoker: ParentNode = document): void {
  const ezAzEv = datumFeloldasa(null).slice(0, 4);
  gyoker.querySelectorAll<HTMLElement>("[data-ev-kulon]").forEach((el) => {
    el.classList.toggle("ev-nelkul-mod", el.dataset.evKulon === ezAzEv);
  });
}
