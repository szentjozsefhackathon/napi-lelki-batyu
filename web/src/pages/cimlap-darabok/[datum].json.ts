/**
 * cimlap-darabok/[datum].json - a címlap "mai" felületének előre legyártott
 * darabja egy napra (lásd a tervet: plans/2026-12-22-cimlap-mai-blokk-kliensoldalon.md).
 *
 * A címlap szkriptje a böngésző helyi napjához tartozó darabot tölti be ide.
 * Csak a generálási ablakba eső napokra készül, mert a darab linkjei is
 * csak ott működnek (lásd NapLink). A HTML ugyanaz a CimlapMa komponens,
 * mint a címlapon.
 */
import type { APIContext } from "astro";
import { experimental_AstroContainer as AstroContainer } from "astro/container";
import CimlapMa from "../../components/CimlapMa.astro";
import { ablakNapjai } from "../../data/batyu";

export async function getStaticPaths() {
  return ablakNapjai().map((nap) => ({ params: { datum: nap.date.ISO } }));
}

export async function GET({ params }: APIContext) {
  const container = await AstroContainer.create();
  const html = await container.renderToString(CimlapMa, {
    props: { iso: params.datum as string },
  });
  return new Response(JSON.stringify({ html }), {
    headers: { "Content-Type": "application/json; charset=utf-8" },
  });
}
