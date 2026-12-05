/**
 * szoveg.ts - a forrásadat szövegmezőinek (text, verses, response, stb.)
 * normalizálása megjelenítéshez.
 *
 * A forrás vegyesen használ szó szerinti sortörést (\n) és <br>-t - a
 * kettő gyakran EGYÜTT fordul elő, ugyanazon sortörés jelölésére
 * (`...szöveg,<br>\nfolytatás...`, kb. a mezők 60%-ában). Ha ilyenkor a
 * \n-t IS <br>-re váltanánk, a már meglévő <br> MELLÉ kerülne egy
 * második - két egymás utáni <br> pedig üres sort (nagy, zavaró
 * térközt) ad, nem egyszerű sortörést. Ezért előbb leszedjük a <br>-t a
 * \n elől (visszaadva a sima \n-t), majd EGYSÉGESEN minden \n-hez
 * hozzáadjuk a saját <br>-jét - így minden sortörés pontosan egy
 * <br>-t kap, akár a forrásban eleve ott volt, akár nem.
 *
 * A mezők a saját, build-időben feldolgozott adatunkból jönnek (nem
 * felhasználói bevitel), ezért a html-ként való beillesztésük biztonságos.
 */
export function torzsHtml(szoveg: string | null | undefined): string {
  if (!szoveg) return "";
  const meglevoBrNelkul = szoveg.replace(/<br\s*\/?>\s*\n/gi, "\n");
  return meglevoBrNelkul.replace(/\r?\n/g, "<br>\n");
}

/**
 * A szöveget bekezdésekre bontja (minden sortörés - akár \n, akár <br> -
 * egy új bekezdés kezdetét jelzi), a klasszikus olvasmányos könyv
 * tipográfiájához: nem térközzel, hanem az első sor behúzásával
 * elkülönített bekezdések (lásd a felhasználó visszajelzését). Ezt
 * CSAK az olvasmány/szentlecke/evangélium jellegű, hosszabb, valódi
 * bekezdésekből álló szövegeknél használjuk (Tetel.astro), nem a rövid
 * mise-könyörgéseknél, ahol az egyszerű <br>-es törzsHtml marad.
 */
export function szovegBekezdesei(szoveg: string | null | undefined): string[] {
  if (!szoveg) return [];
  const egysegesitett = szoveg
    .replace(/<br\s*\/?>\s*\n/gi, "\n")
    .replace(/<br\s*\/?>/gi, "\n");
  return egysegesitett
    .split(/\r?\n/)
    .map((bekezdes) => bekezdes.trim())
    .filter((bekezdes) => bekezdes.length > 0);
}
