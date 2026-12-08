import { createPublicAnalytics } from "../analytics.js?v=landing-1";
const analytics = createPublicAnalytics();
const page = document.querySelector("#page");
const alternate = document.querySelector("#alternate");
const editions = {
  [document.documentElement.lang]: page.innerHTML,
  [alternate.lang]: alternate.innerHTML,
};
function recordView() {
  analytics.pageView({
    href: location.href,
    title: document.title,
    language: document.documentElement.lang,
    pageType: "landing",
  });
}
const reduce = matchMedia("(prefers-reduced-motion: reduce)");
let order = [...page.querySelectorAll("[data-panel]")].map(el => Number(el.dataset.panel));
let requested = order[0];
let turn = null;
let observer;

function paintStack() {
  for (const card of page.querySelectorAll("[data-panel]")) {
    const depth = order.indexOf(Number(card.dataset.panel));
    card.dataset.depth = depth;
    card.inert = depth !== 0;
    card.setAttribute("aria-hidden", String(depth !== 0));
  }
  for (const button of page.querySelectorAll("[data-lens]")) {
    button.setAttribute("aria-pressed", String(Number(button.dataset.lens) === order[0]));
  }
}

function select(n) {
  requested = n;
  if (turn || requested === order[0]) return;
  const previous = order[0];
  const outgoing = page.querySelector('[data-panel="' + previous + '"]');
  const incoming = page.querySelector('[data-panel="' + n + '"]');
  const from = getComputedStyle(incoming).transform;
  order = [n, ...order.filter(i => i !== previous && i !== n), previous];
  paintStack();
  if (reduce.matches) return;

  // At the outermost point the outgoing sheet slips behind the other two.
  const reach = Math.min(outgoing.offsetWidth * 0.28, 110);
  const drawn = `translate(${reach}px, -14px) rotate(9deg) scale(.98)`;
  const animation = outgoing.animate([
    { transform: "none", zIndex: 4, offset: 0, easing: "cubic-bezier(.2,.72,.28,1)" },
    { transform: drawn, zIndex: 4, offset: 0.45 },
    { transform: drawn, zIndex: 1, offset: 0.451, easing: "cubic-bezier(.25,.7,.18,1)" },
    { transform: getComputedStyle(outgoing).transform, zIndex: 1, offset: 1 }
  ], { duration: 580 });
  incoming.animate([
    { transform: from }, { transform: "translate(-5px,-2px) rotate(-.6deg)", offset: 0.5 },
    { transform: "none" }
  ], { duration: 510, easing: "ease-in-out" });
  turn = animation;
  animation.finished.catch(() => {}).then(() => {
    if (turn !== animation) return;
    turn = null;
    select(requested);
  });
}
function observe() {
  observer?.disconnect();
  if (reduce.matches || !("IntersectionObserver" in window)) return;
  observer = new IntersectionObserver(
    (entries) => {
      for (const e of entries)
        if (e.isIntersecting) {
          observer.unobserve(e.target);
          if (!reduce.matches)
            e.target.animate(
              [
                { transform: "translateY(12px)", opacity: 0.68 },
                { transform: "none", opacity: 1 },
              ],
              {
                duration: 440,
                delay: e.target.matches(".reading+.reading") ? 65 : 0,
                easing: "cubic-bezier(.2,.8,.2,1)",
              },
            );
        }
    },
    { threshold: 0.15 },
  );
  page
    .querySelectorAll(".reading,.closing")
    .forEach((el) => observer.observe(el));
}
function show(l) {
  turn?.cancel();
  turn = null;
  page.innerHTML = editions[l];
  document.documentElement.lang = l;
  document.title = page.querySelector("h1").textContent + " · FeedMob";
  document.querySelector("meta[name=description]").content =
    page.querySelector(".slogan").textContent;
  paintStack();
  select(requested);
  observe();
}
observe();
recordView();
page.querySelector(".hero").classList.add("entrance");
page.addEventListener("click", (e) => {
  const b = e.target.closest("button");
  if (!b) return;
  if (b.hasAttribute("data-lens")) select(+b.dataset.lens);
  else if (b.dataset.lang && b.dataset.lang !== document.documentElement.lang) {
    const l = b.dataset.lang;
    show(l);
    if (location.protocol !== "file:") {
      const u = new URL(location.href);
      u.searchParams.set("lang", l);
      history.replaceState(null, "", u);
    }
    document.querySelector('link[rel="canonical"]').href =
      document.querySelector('link[hreflang="' + l + '"]').href;
    recordView();
    page
      .querySelector('[data-lang="' + l + '"]')
      .focus({ preventScroll: true });
  }
});
reduce.addEventListener("change", () => {
  if (reduce.matches)
    page.getAnimations({ subtree: true }).forEach((a) => a.cancel());
  observe();
});
const bar = document.querySelector(".bar-progress");
let pending = false;
function progress() {
  pending = false;
  const max = document.documentElement.scrollHeight - innerHeight;
  bar.style.transform =
    "scaleX(" + (max > 0 ? Math.min(1, Math.max(0, scrollY / max)) : 0) + ")";
}
function schedule() {
  if (!pending) {
    pending = true;
    requestAnimationFrame(progress);
  }
}
addEventListener("scroll", schedule, { passive: true });
addEventListener("resize", schedule);
new ResizeObserver(schedule).observe(page);
progress();
