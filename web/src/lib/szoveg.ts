/**
 * szoveg.ts - a forrásadat szövegmezőinek (text, verses, response, stb.)
 * normalizálása megjelenítéshez.
 *
 * A forrás vegyesen használ szó szerinti sortörést (\n) és <br>-t - mindkettő
 * előfordul, ezért a \n-t <br>-re váltjuk, a meglévő <br>-t érintetlenül
 * hagyva. A mezők a saját, build-időben feldolgozott adatunkból jönnek (nem
 * felhasználói bevitel), ezért a html-ként való beillesztésük biztonságos.
 */
export function torzsHtml(szoveg: string | null | undefined): string {
  if (!szoveg) return "";
  return szoveg.replace(/\r?\n/g, "<br>\n");
}
