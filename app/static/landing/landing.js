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
let index = 0,
  observer;
function select(n, animate = true) {
  const panels = page.querySelectorAll("[data-panel]"),
    incoming = panels[n],
    outgoing = panels[index];
  if (!incoming) return;
  for (const el of panels) {
    el.getAnimations().forEach((a) => a.cancel());
    el.style.visibility = "";
    el.inert = el !== incoming;
    el.setAttribute("aria-hidden", el === incoming ? "false" : "true");
  }
  page
    .querySelectorAll("[data-lens]")
    .forEach((b) =>
      b.setAttribute("aria-pressed", String(+b.dataset.lens === n)),
    );
  page.querySelector(".page-no").textContent = "0" + (n + 1) + " / 03";
  if (animate && n !== index && !reduce.matches) {
    const dir = n > index ? 1 : -1;
    outgoing.animate(
      [
        { visibility: "visible", opacity: 1, transform: "none" },
        {
          visibility: "visible",
          opacity: 0,
          transform: "translateX(" + -10 * dir + "px)",
        },
      ],
      { duration: 160, easing: "ease-out" },
    );
    incoming.animate(
      [
        {
          opacity: 0,
          transform:
            "translateX(" + 16 * dir + "px) rotate(" + 0.7 * dir + "deg)",
        },
        { opacity: 1, transform: "none" },
      ],
      { duration: 375, easing: "cubic-bezier(.18,.75,.22,1)" },
    );
  }
  index = n;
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
  page.innerHTML = editions[l];
  document.documentElement.lang = l;
  document.title = page.querySelector("h1").textContent + " · FeedMob";
  document.querySelector("meta[name=description]").content =
    page.querySelector(".slogan").textContent;
  select(index, false);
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
