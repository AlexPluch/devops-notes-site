// personnalisation.ts : adaptations propres à ce site, branchées dans quartz.ts.
// Tout est ici pour ne pas modifier le cœur de Quartz ni ses plugins (mises à jour sans conflit).
import type { Element, Root } from "hast"
import { h } from "preact"
import { visit } from "unist-util-visit"
import frFR from "./quartz/i18n/locales/fr-FR"
import type { QuartzTransformerPluginInstance } from "./quartz/plugins/types"
import { siteBasePath } from "./quartz/util/basePath"

// Description par défaut (pages de tags et de dossiers) : « Aucune description fournie » sinon.
;(frFR.propertyDefaults as { description: string }).description =
  "Notes de formation DevOps : concepts, synthèses et schémas, module par module."

/**
 * Google Fonts choisit le format selon le navigateur annoncé : sans User-Agent récent il renvoie
 * du TTF (3 fois plus lourd). Limité à la feuille du site (« display=swap ») : le générateur
 * d'images de partage a besoin du TTF.
 */
const fetchOrigine = globalThis.fetch
globalThis.fetch = ((url: RequestInfo | URL, init?: RequestInit) => {
  const adresse = String(url instanceof Request ? url.url : url)
  if (adresse.startsWith("https://fonts.googleapis.com/") && adresse.includes("display=swap")) {
    const headers = new Headers(init?.headers)
    headers.set(
      "User-Agent",
      "Mozilla/5.0 (X11; Linux x86_64; rv:140.0) Gecko/20100101 Firefox/140.0",
    )
    return fetchOrigine(url, { ...init, headers })
  }
  return fetchOrigine(url, init)
}) as typeof fetch

/** d3 et pixi (graphe) servis par le site au lieu de jsDelivr. Fichiers : quartz/static/vendor/. */
const BIBLIOTHEQUES: [string, string][] = [
  ["https://cdn.jsdelivr.net/npm/d3@7.9.2/dist/d3.min.js", "d3-7.9.2.min.js"],
  ["https://cdn.jsdelivr.net/npm/pixi.js@8.23.0/dist/pixi.min.js", "pixi-8.23.0.min.js"],
]
const localiser = (script: string) =>
  BIBLIOTHEQUES.reduce(
    (s, [cdn, fichier]) =>
      s.replaceAll(
        `"${cdn}"`,
        `((document.body.dataset.basepath||"").replace(/\\/$/,"")+"/static/vendor/${fichier}")`,
      ),
    script,
  )

/** Parcourt la mise en page et réécrit les scripts des composants qui appellent le CDN. */
export function hebergerBibliotheques(racine: unknown): void {
  const vus = new Set<unknown>()
  let remplaces = 0
  const parcourir = (x: unknown) => {
    if (x === null || (typeof x !== "object" && typeof x !== "function") || vus.has(x)) return
    vus.add(x)
    const objet = x as Record<string, unknown>
    for (const cle of ["beforeDOMLoaded", "afterDOMLoaded"]) {
      const v = objet[cle]
      const nouveau =
        typeof v === "string"
          ? localiser(v)
          : Array.isArray(v)
            ? v.map((s) => (typeof s === "string" ? localiser(s) : s))
            : v
      if (JSON.stringify(nouveau) !== JSON.stringify(v)) {
        objet[cle] = nouveau
        remplaces++
      }
    }
    Object.values(objet).forEach(parcourir)
  }
  parcourir(racine)
  if (remplaces === 0) {
    console.warn(
      "[personnalisation] d3/pixi introuvables dans le graphe : version du plugin changée ?",
    )
  }
}

const element = (
  tagName: string,
  properties: Element["properties"],
  children: Element["children"],
): Element => ({ type: "element", tagName, properties, children })

const PLAN_MINIMUM = 4 // en dessous, un sommaire n'aide pas

/** Sommaire repliable (mobile, tablette), liens vers des notes non publiées, images différées. */
function adapterArticle() {
  return (tree: Root, file: { data: Record<string, unknown> }) => {
    visit(tree, "element", (n: Element) => {
      if (n.tagName === "img") n.properties.loading ??= "lazy"
      const classes = Array.isArray(n.properties.className) ? n.properties.className : []
      if (n.tagName === "a" && classes.includes("broken")) {
        n.tagName = "span"
        n.properties = { className: ["non-publiee"], title: "Note non publiée sur ce site" }
      }
    })
    const toc = (file.data.toc ?? []) as { depth: number; text: string; slug: string }[]
    const entrees = toc.filter((e) => e.depth <= 1)
    if (entrees.length < PLAN_MINIMUM) return
    tree.children.unshift(
      element("details", { className: ["sommaire-mobile"] }, [
        element("summary", {}, [{ type: "text", value: "Sommaire" }]),
        element(
          "ul",
          {},
          entrees.map((e) =>
            element("li", { className: [`niveau-${e.depth}`] }, [
              element("a", { href: `#${e.slug}` }, [{ type: "text", value: e.text }]),
            ]),
          ),
        ),
      ]),
    )
  }
}

// Exécuté dans le navigateur, à chaque page (événement « nav » de Quartz).
const SCRIPT = `
(() => {
  const libelles = [[".global-graph-icon", "Ouvrir le graphe complet"], [".expand-button", "Agrandir le schéma"], [".clipboard-button", "Copier le code"], [".breadcrumb-container", "Fil d'Ariane"]]
  const menu = () => [...document.querySelectorAll("button.mobile-explorer")].find((b) => b.offsetParent)
  const ouvert = () => { const b = menu(); return b && b.getAttribute("aria-expanded") === "true" ? b : null }
  const poser = (el, nom, valeur) => { if (el.getAttribute(nom) !== valeur) el.setAttribute(nom, valeur) }

  const accorder = () => {
    for (const [sel, texte] of libelles) document.querySelectorAll(sel).forEach((el) => poser(el, "aria-label", texte))
    document.querySelectorAll(".explorer .folder-icon").forEach((icone) => {
      const ligne = icone.closest(".folder-container")
      const contenu = ligne && ligne.nextElementSibling
      if (!contenu) return
      poser(icone, "role", "button")
      poser(icone, "tabindex", "0")
      poser(icone, "aria-expanded", String(contenu.classList.contains("open")))
      poser(icone, "aria-label", "Dossier " + ligne.textContent.trim())
    })
    document.querySelectorAll(".callout.is-collapsible > .callout-title").forEach((titre) => {
      poser(titre, "role", "button")
      poser(titre, "tabindex", "0")
      poser(titre, "aria-expanded", String(!titre.parentElement.classList.contains("is-collapsed")))
    })
    const cache = Boolean(ouvert())
    document.querySelectorAll("#quartz-body > .center, #quartz-body > .right, #quartz-body > footer").forEach((el) => { if (el.inert !== cache) el.inert = cache })
  }
  let prevu = false
  const planifier = () => { if (!prevu) { prevu = true; setTimeout(() => { prevu = false; accorder() }, 50) } }
  new MutationObserver(planifier).observe(document.documentElement, { subtree: true, childList: true, attributes: true, attributeFilter: ["class", "aria-expanded"] })
  addEventListener("resize", planifier)

  document.addEventListener("keydown", (e) => {
    if ((e.key === "Enter" || e.key === " ") && e.target instanceof Element && e.target.matches(".folder-icon, .is-collapsible > .callout-title")) {
      e.preventDefault()
      e.target.click()
    }
    const bouton = e.key === "Escape" && ouvert()
    if (bouton) { bouton.click(); bouton.focus() }
  })
  document.addEventListener("click", (e) => {
    if (e.target instanceof Element && e.target.closest(".sommaire-mobile a")) e.target.closest("details").open = false
  })

  document.addEventListener("nav", async () => {
    if (!document.querySelector(".lien-evitement")) {
      const lien = document.createElement("a")
      lien.className = "lien-evitement"
      lien.href = "#contenu"
      lien.textContent = "Aller au contenu"
      lien.addEventListener("click", (e) => {
        e.preventDefault()
        const cible = document.querySelector("main") || document.querySelector("article")
        if (cible) { cible.tabIndex = -1; cible.focus() }
      })
      document.body.prepend(lien)
    }
    accorder()
    const article = document.body.dataset.slug === "404" && document.querySelector("article")
    if (article && !article.querySelector(".modules-404") && typeof fetchData !== "undefined") {
      const index = await fetchData
      const base = (document.body.dataset.basepath || "").replace(/\\/$/, "")
      const modules = Object.keys(index).filter((s) => /^\\d\\d---[^/]+\\/index$/.test(s)).sort()
      const bloc = document.createElement("nav")
      bloc.className = "modules-404"
      bloc.setAttribute("aria-label", "Modules")
      const titre = document.createElement("h2")
      titre.textContent = "Les modules"
      const liste = document.createElement("ul")
      for (const s of modules) {
        const a = document.createElement("a")
        a.href = base + "/" + s.replace(/index$/, "")
        a.textContent = index[s].title
        const li = document.createElement("li")
        li.append(a)
        liste.append(li)
      }
      bloc.append(titre, liste)
      article.append(bloc)
    }
  })
})()
`

export const Personnalisation = (): QuartzTransformerPluginInstance => ({
  name: "Personnalisation",
  htmlPlugins: () => [adapterArticle],
  externalResources: (ctx) => ({
    js: [{ script: SCRIPT, loadTime: "afterDOMReady", contentType: "inline" }],
    additionalHead: [
      // La page 404 est servie à n'importe quelle profondeur : le chemin relatif des polices y casse
      (page) =>
        page.slug === "404"
          ? h("link", {
              rel: "stylesheet",
              href: `${siteBasePath(ctx.argv, ctx.cfg.configuration.baseUrl)}/static/fonts/quartz-fonts.css`,
            })
          : (null as never),
    ],
  }),
})
