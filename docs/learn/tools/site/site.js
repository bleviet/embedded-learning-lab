/* Behaviour of the learning website. No content lives here: everything is derived from
   what tools/site.py rendered out of the Markdown. Progress is kept in localStorage,
   keyed by chapter id (a1, h2, ...), so English and German share it. */
(() => {
  "use strict";
  const body = document.body;
  const lang = body.dataset.lang, root = body.dataset.root, cid = body.dataset.cid;
  const $ = (sel, el = document) => el.querySelector(sel);
  const $$ = (sel, el = document) => [...el.querySelectorAll(sel)];
  const el = (tag, attrs = {}, ...kids) => {
    const node = document.createElement(tag);
    for (const [k, v] of Object.entries(attrs)) {
      if (k === "class") node.className = v;
      else if (k.startsWith("on")) node.addEventListener(k.slice(2), v);
      else node.setAttribute(k, v);
    }
    node.append(...kids);
    return node;
  };
  const T = {
    en: {
      copy: "Copy", copied: "Copied", stepDone: "Done", stepTodo: "Mark step done",
      knew: "I knew it", again: "Review again", graded: "How did you do?", score: "known",
      mark: "Mark chapter as done", marked: "Chapter done ✓", markHint: "Finished reading? Your progress is stored in this browser only.",
      resume: "Continue where you left off", start: "Start with", go: "Open",
      cards: "Practise with flashcards", reveal: "Show meaning", world: "Closest thing in your world",
      left: "left", allKnown: "All terms known. Well done.", close: "Close", none: "Nothing found.",
      play: "Play", pause: "Pause", restart: "Restart", speed: "Speed", reset: "Reset progress",
      stepBack: "Previous step", stepNext: "Next step", stepOf: "Step",
      resetAsk: "Delete all stored progress (chapters, steps, self-checks)?",
      s3prev: "Back", s3next: "Next step", s3step: "step", s3front: "Side", s3top: "Top", s3gap: "Floor distance",
      s3hint: "3D model. Drag to turn it. Arrow keys step through the journey, Shift and arrow keys turn the model.",
    },
    de: {
      copy: "Kopieren", copied: "Kopiert", stepDone: "Erledigt", stepTodo: "Schritt abhaken",
      knew: "Gewusst", again: "Nochmal ansehen", graded: "Wie lief es?", score: "gewusst",
      mark: "Kapitel als erledigt markieren", marked: "Kapitel erledigt ✓", markHint: "Fertig gelesen? Dein Fortschritt wird nur in diesem Browser gespeichert.",
      resume: "Dort weitermachen, wo du aufgehört hast", start: "Beginne mit", go: "Öffnen",
      cards: "Mit Karteikarten üben", reveal: "Bedeutung zeigen", world: "Am nächsten in deiner Welt",
      left: "übrig", allKnown: "Alle Begriffe gewusst. Gut gemacht.", close: "Schließen", none: "Nichts gefunden.",
      play: "Abspielen", pause: "Pause", restart: "Von vorn", speed: "Tempo", reset: "Fortschritt zurücksetzen",
      stepBack: "Vorheriger Schritt", stepNext: "Nächster Schritt", stepOf: "Schritt",
      resetAsk: "Den gesamten gespeicherten Fortschritt (Kapitel, Schritte, Selbsttests) löschen?",
      s3prev: "Zurück", s3next: "Nächster Schritt", s3step: "Schritt", s3front: "Seite", s3top: "Oben", s3gap: "Stockwerk-Abstand",
      s3hint: "3D-Modell. Zum Drehen ziehen. Pfeiltasten gehen die Reise durch, Umschalt und Pfeiltasten drehen das Modell.",
    },
  }[lang];

  /* ------------------------------------------------------------------ state */
  const KEY = "ell:progress";
  let state;
  try { state = JSON.parse(localStorage.getItem(KEY)) || {}; } catch { state = {}; }
  for (const k of ["done", "steps", "quiz"]) state[k] ||= {};
  const save = () => { try { localStorage.setItem(KEY, JSON.stringify(state)); } catch { /* private mode */ } };
  try { localStorage.setItem("ell:lang", lang); } catch { /* ignore */ }

  function paintProgress() {
    $$("a[data-cid]").forEach(a => a.classList.toggle("done", !!state.done[a.dataset.cid]));
    const meter = $(".meter");
    if (!meter) return;
    const ids = new Set($$(".sidebar a[data-cid]").map(a => a.dataset.cid));
    const n = [...ids].filter(id => state.done[id]).length;
    $("b", meter).textContent = n;
    $(".bar i", meter).style.width = (ids.size ? 100 * n / ids.size : 0) + "%";
  }

  /* -------------------------------------------------------------- top bar */
  $("#theme").addEventListener("click", () => {
    const next = document.documentElement.dataset.theme === "dark" ? "light" : "dark";
    document.documentElement.dataset.theme = next;
    try { localStorage.setItem("ell:theme", next); } catch { /* ignore */ }
  });
  $("#menu").addEventListener("click", () => body.classList.toggle("nav-open"));
  $("main").addEventListener("click", () => body.classList.remove("nav-open"));
  $(".sidebar a.active")?.scrollIntoView({ block: "center" });
  const readbar = $(".readbar i");
  const onScroll = () => {
    const max = document.documentElement.scrollHeight - innerHeight;
    readbar.style.width = (max > 0 ? 100 * scrollY / max : 0) + "%";
  };
  addEventListener("scroll", onScroll, { passive: true });
  onScroll();

  /* --------------------------------------------------- table of contents */
  const tocLinks = new Map($$(".toc a").map(a => [decodeURIComponent(a.hash.slice(1)), a]));
  if (tocLinks.size) {
    const heads = $$(".prose h2, .prose h3").filter(h => tocLinks.has(h.id));
    const spy = () => {
      let cur = heads[0];
      for (const h of heads) if (h.getBoundingClientRect().top < 120) cur = h;
      tocLinks.forEach((a, id) => a.classList.toggle("here", cur && id === cur.id));
    };
    addEventListener("scroll", spy, { passive: true });
    spy();
  }

  /* ----------------------------------------------------------- code copy */
  $$(".prose pre").forEach(pre => {
    const btn = el("button", { class: "copy", type: "button" }, T.copy);
    btn.addEventListener("click", async () => {
      await navigator.clipboard.writeText($("code", pre).textContent);
      btn.textContent = T.copied;
      setTimeout(() => (btn.textContent = T.copy), 1200);
    });
    pre.append(btn);
  });

  /* ------------------------------------------------------- tutorial steps */
  const steps = $$(".prose h2").filter(h => /^(Step|Schritt)\s+\d+/.test(h.textContent));
  const stepState = () => (state.steps[cid] ||= {});
  function paintSteps() {
    const st = stepState();
    steps.forEach((h, i) => {
      const on = !!st[i];
      const btn = $(".stepbox", h);
      btn.setAttribute("aria-pressed", on);
      btn.textContent = on ? "✓ " + T.stepDone : T.stepTodo;
      tocLinks.get(h.id)?.classList.toggle("checked", on);
    });
  }
  if (cid && steps.length) {
    steps.forEach((h, i) => {
      h.prepend(el("button", {
        class: "stepbox", type: "button",
        onclick: () => {
          const st = stepState();
          st[i] = !st[i];
          if (steps.every((_, j) => st[j])) setDone(true);
          save(); paintSteps();
        },
      }));
    });
    paintSteps();
  }

  /* ---------------------------------------------------------- self-check */
  const quizzes = $$(".prose details").filter(d => /^\s*\d+\./.test($("summary", d)?.textContent || ""));
  if (cid && quizzes.length) {
    const qs = () => (state.quiz[cid] ||= {});
    const score = el("div", { class: "score" }, el("div", { class: "bar" }, el("i")), el("span"));
    quizzes[0].before(score);
    const paint = () => {
      const st = qs();
      quizzes.forEach((d, i) => {
        d.classList.toggle("ok", st[i] === "ok");
        d.classList.toggle("again", st[i] === "again");
        $$(".grade button", d).forEach(b => b.setAttribute("aria-pressed", b.className === st[i]));
      });
      const n = quizzes.filter((_, i) => st[i] === "ok").length;
      $("span", score).textContent = `${n} / ${quizzes.length} ${T.score}`;
      $("i", score).style.width = 100 * n / quizzes.length + "%";
    };
    quizzes.forEach((d, i) => {
      d.classList.add("quiz");
      const grade = v => () => { const st = qs(); st[i] = st[i] === v ? undefined : v; save(); paint(); };
      d.append(el("div", { class: "grade" }, T.graded,
        el("button", { class: "ok", type: "button", onclick: grade("ok") }, T.knew),
        el("button", { class: "again", type: "button", onclick: grade("again") }, T.again)));
    });
    paint();
  }

  /* ------------------------------------------------------ chapter done */
  const slot = $(".done-slot");
  let doneBtn;
  function setDone(on) {
    if (on) state.done[cid] = true; else delete state.done[cid];
    save(); paintProgress();
    if (doneBtn) {
      doneBtn.setAttribute("aria-pressed", on);
      doneBtn.textContent = on ? T.marked : T.mark;
    }
  }
  if (cid && slot) {
    doneBtn = el("button", { class: "btn primary", type: "button", onclick: () => setDone(!state.done[cid]) });
    slot.append(el("p", {}, T.markHint), doneBtn);
    setDone(!!state.done[cid]);
    state.last = { cid, url: body.dataset.self.replace(/^[a-z]{2}\//, ""), label: body.dataset.label };
    save();
  }
  paintProgress();

  /* ------------------------------------------------- home: resume + cards */
  if (body.dataset.kind === "home") {
    const first = $(".sidebar a[data-cid]");
    const todo = $$(".sidebar a[data-cid]").find(a => !state.done[a.dataset.cid]);
    const last = state.last && $(`.sidebar a[data-cid="${state.last.cid}"]`);
    const target = last && !state.done[state.last.cid] ? last : todo;
    if (target) {
      const started = Object.keys(state.done).length || last;
      $(".prose h1").after(el("div", { class: "resume" },
        el("span", {}, el("small", {}, started ? T.resume : T.start), [...target.children].map(s => s.textContent).join(" · ")),
        el("a", { class: "btn primary", href: target.href }, T.go)));
    }
    const table = $("table.glossary");
    if (table) table.before(el("p", {}, el("button", { class: "btn", type: "button", onclick: flashcards }, "▶ " + T.cards)));
    $(".prose").append(el("p", {}, el("button", {
      class: "btn", type: "button",
      onclick: () => { if (confirm(T.resetAsk)) { localStorage.removeItem(KEY); location.reload(); } },
    }, T.reset)));
  }

  function overlay(cls, onClose) {
    const box = el("div", { class: "overlay " + cls, role: "dialog", "aria-modal": "true" });
    const close = () => { box.remove(); removeEventListener("keydown", key); onClose?.(); };
    const key = e => { if (e.key === "Escape") close(); };
    addEventListener("keydown", key);
    box.addEventListener("click", e => { if (e.target === box) close(); });
    document.body.append(box);
    return { box, close };
  }

  function flashcards() {
    const G = window.GLOSSARY || {};
    let deck = Object.keys(G).sort(() => Math.random() - 0.5);
    const { box, close } = overlay("");
    const card = el("div", { class: "cards" });
    box.append(card);
    const show = () => {
      if (!deck.length) {
        card.replaceChildren(el("h3", {}, T.allKnown), el("button", { class: "btn primary", onclick: close }, T.close));
        $("button", card).focus();
        return;
      }
      const t = G[deck[0]];
      const back = el("div", { class: "back" });
      const reveal = el("button", { class: "btn primary", type: "button" }, T.reveal);
      const row = el("div", { class: "row" }, reveal, el("button", { class: "btn", type: "button", onclick: close }, T.close));
      reveal.addEventListener("click", () => {
        back.innerHTML = `<p>${t.m}</p>` + (t.l ? `<p class="like"><small>${T.world}</small><br>${t.l}</p>` : "");
        const next = knew => () => { const k = deck.shift(); if (!knew) deck.push(k); show(); };
        reveal.replaceWith(
          el("button", { class: "btn primary", type: "button", onclick: next(true) }, T.knew),
          el("button", { class: "btn", type: "button", onclick: next(false) }, T.again));
        $("button", row).focus();
      });
      card.replaceChildren(el("div", { class: "count" }, `${deck.length} ${T.left}`), el("h3", {}, t.n), back, row);
      reveal.focus();
    };
    show();
  }

  /* ------------------------------------------------------ glossary pop-up */
  let pop;
  const hidePop = () => { pop?.remove(); pop = null; };
  function showPop(span) {
    const t = (window.GLOSSARY || {})[span.dataset.term];
    if (!t) return;
    hidePop();
    pop = el("div", { class: "pop", role: "tooltip" });
    pop.innerHTML = `<b>${t.n}</b>${t.m}` + (t.l ? `<div class="like"><span>${T.world}</span>${t.l}</div>` : "");
    document.body.append(pop);
    const r = span.getBoundingClientRect();
    const left = Math.max(8, Math.min(r.left, innerWidth - pop.offsetWidth - 8));
    const below = r.bottom + pop.offsetHeight + 12 < innerHeight;
    pop.style.left = left + scrollX + "px";
    pop.style.top = (below ? r.bottom + 6 : r.top - pop.offsetHeight - 6) + scrollY + "px";
  }
  $$(".term").forEach(span => {
    span.addEventListener("mouseenter", () => showPop(span));
    span.addEventListener("mouseleave", hidePop);
    span.addEventListener("focus", () => showPop(span));
    span.addEventListener("blur", hidePop);
    span.addEventListener("click", e => { e.stopPropagation(); showPop(span); });
  });
  document.addEventListener("click", hidePop);

  /* ------------------------------------------------------- diagram viewer */
  $$("figure.diagram").forEach(fig => fig.addEventListener("click", () => {
    const src = $("img", fig);
    let s = 1, x = 0, y = 0, drag = null;
    const { box, close } = overlay("viewer");
    const img = el("img", { src: src.src, alt: src.alt, draggable: "false" });
    const apply = () => { img.style.transform = `translate(${x}px, ${y}px) scale(${s})`; };
    const zoom = (f, cx, cy) => {
      const r = img.getBoundingClientRect();
      const n = Math.min(12, Math.max(0.5, s * f));
      x -= (cx - r.left) * (n / s - 1); y -= (cy - r.top) * (n / s - 1); s = n; apply();
    };
    const mid = f => () => zoom(f, innerWidth / 2, innerHeight / 2);
    box.append(img, el("div", { class: "tools" },
      el("button", { title: "+", onclick: mid(1.4) }, "+"),
      el("button", { title: "−", onclick: mid(1 / 1.4) }, "−"),
      el("button", { title: "1:1", onclick: () => { s = 1; x = y = 0; apply(); } }, "⟲"),
      el("button", { title: T.close, onclick: close }, "✕")));
    box.addEventListener("wheel", e => { e.preventDefault(); zoom(e.deltaY < 0 ? 1.2 : 1 / 1.2, e.clientX, e.clientY); }, { passive: false });
    box.addEventListener("pointerdown", e => {
      if (e.target.closest(".tools")) return;
      drag = { px: e.clientX, py: e.clientY, x, y, moved: false };
      box.setPointerCapture(e.pointerId);
    });
    box.addEventListener("pointermove", e => {
      if (!drag) return;
      x = drag.x + e.clientX - drag.px; y = drag.y + e.clientY - drag.py;
      if (Math.abs(e.clientX - drag.px) + Math.abs(e.clientY - drag.py) > 4) drag.moved = true;
      apply();
    });
    box.addEventListener("pointerup", () => { setTimeout(() => (drag = null)); });
    box.addEventListener("click", e => { if (drag?.moved) e.stopImmediatePropagation(); }, true);
  }));

  /* ----------------------------------------------------- animation player */
  $$("figure.anim").forEach(fig => {
    const svg = $("svg", fig), dur = parseFloat(fig.dataset.dur);
    if (!svg || !dur || !svg.pauseAnimations) return;
    let t = 0, speed = 1, playing = !matchMedia("(prefers-reduced-motion: reduce)").matches, visible = true, prev = null;
    /* Steps, if the SVG lists them: Next plays one step and stops at its end, Back
       replays the step before. A step ends where the next one starts. */
    let marks = [];
    try { marks = JSON.parse(svg.dataset.steps || "[]"); } catch { /* no steps */ }
    const ends = marks.map((m, i) => (i + 1 < marks.length ? marks[i + 1][0] : dur) - 0.02);
    let stopAt = null;
    const current = () => { let i = -1; marks.forEach((m, j) => { if (m[0] <= t - 0.03) i = j; }); return i; };
    const playStep = i => {
      if (i < 0) { t = 0; playing = false; stopAt = null; paint(); return; }
      if (i >= marks.length) return;
      t = marks[i][0]; stopAt = ends[i]; playing = true; paint();
    };
    const stepOut = el("output", { class: "step" });
    const play = el("button", { type: "button" });
    const range = el("input", { type: "range", min: 0, max: dur, step: 0.05, value: 0, "aria-label": "Time" });
    const out = el("output");
    const sel = el("select", { "aria-label": T.speed }, ...[0.25, 0.5, 1, 2].map(v => el("option", { value: v }, v + "×")));
    sel.value = "1";
    const paint = () => {
      svg.setCurrentTime(t);
      range.value = t;
      out.textContent = `${t.toFixed(1)} / ${dur.toFixed(0)} s`;
      if (marks.length) {
        const i = current();
        stepOut.textContent = i < 0 ? "" : `${T.stepOf} ${i + 1} / ${marks.length} · ${marks[i][1]}`;
      }
      play.textContent = playing ? "❚❚" : "▶";
      play.title = playing ? T.pause : T.play;
      play.setAttribute("aria-label", play.title);
    };
    const tick = now => {
      if (playing && visible && prev !== null) {
        t += (now - prev) / 1000 * speed;
        if (stopAt !== null && t >= stopAt) { t = stopAt; stopAt = null; playing = false; }
        t %= dur;
        paint();
      }
      prev = now;
      requestAnimationFrame(tick);
    };
    play.addEventListener("click", () => { playing = !playing; stopAt = null; paint(); });
    range.addEventListener("input", () => { playing = false; stopAt = null; t = +range.value; paint(); });
    sel.addEventListener("change", () => { speed = +sel.value; });
    const restart = el("button", { type: "button", title: T.restart, "aria-label": T.restart, onclick: () => { t = 0; paint(); } }, "⏮");
    $(".anim-ctl", fig).append(play, restart, range, out, sel);
    if (marks.length) {
      const back = el("button", { type: "button", class: "stepbtn", onclick: () => playStep(current() - 1) }, "◀ " + T.stepBack);
      const next = el("button", { type: "button", class: "stepbtn", onclick: () => playStep(current() + 1) }, T.stepNext + " ▶");
      fig.insertBefore(el("div", { class: "anim-steps" }, back, stepOut, next), $(".anim-ctl", fig));
      fig.tabIndex = 0;
      fig.addEventListener("keydown", e => {
        if (e.target !== fig) return;
        if (e.key === "ArrowRight") { e.preventDefault(); next.click(); }
        if (e.key === "ArrowLeft") { e.preventDefault(); back.click(); }
      });
      playing = false;            // with steps, wait for the reader
    }
    new IntersectionObserver(es => { visible = es[0].isIntersecting; }).observe(fig);
    svg.pauseAnimations();
    paint();
    requestAnimationFrame(tick);
  });

  /* -------------------------------------------------------------- 3D scenes */
  /* A scene is a stack of floors with boxes on them and a token that moves from box
     to box. Everything is HTML placed with CSS 3D transforms: the world is rotated by
     --rx and --rz, and labels undo that rotation so they always face the reader. */
  const W = 560, D = 300, BOX_H = 28;
  $$("figure.scene3d").forEach(fig => {
    let scene;
    try { scene = JSON.parse($('script[type="application/json"]', fig).textContent); } catch { return; }
    const floors = scene.floors, n = floors.length, cols = scene.columns || 6;
    const kOf = i => (n - 1) / 2 - i;                       // floor 0 is the top one
    const where = {};
    const view = el("div", { class: "s3-view", tabindex: "0", role: "application", "aria-label": T.s3hint });
    const world = el("div", { class: "s3-world" });
    const bb = (cls, x, y, z, ...kids) => {
      const node = el("div", { class: "s3-bb " + cls }, ...kids);
      node.style.setProperty("--x", x + "px"); node.style.setProperty("--y", y + "px"); node.style.setProperty("--z", z);
      return node;
    };
    const text = el("div", { class: "s3-text", "aria-live": "polite" });
    let info = null;
    floors.forEach((f, i) => {
      const fl = el("div", { class: "s3-floor" }, el("div", { class: "s3-slab" }));
      fl.style.setProperty("--k", kOf(i)); fl.style.setProperty("--c", f.color || "#dae8fc");
      const tag = el("span", {}, f.label);
      tag.addEventListener("click", () => { info = `<small>${f.label}</small><p>${f.note}</p>`; paint(); });
      fl.append(bb("lvl", -14, D / 2, "0px", tag));
      f.boxes.forEach(b => {
        const w = W / cols * b.span - 20, x = W / cols * b.col + 10;
        const blk = el("div", { class: "s3-blk" }, ...["t", "n", "s", "w", "e"].map(c => el("i", { class: c })));
        blk.style.left = x + "px"; blk.style.width = w + "px";
        if (b.kind) blk.classList.add(b.kind);
        blk.addEventListener("click", () => { info = `<small>${f.label} · ${b.label}</small><p>${b.note || f.note}</p>`; paint(); });
        fl.append(blk, bb("", x + w / 2, D / 2 + 42, BOX_H + 16 + "px",
          el("span", {}, b.label, ...(b.sub ? [el("br"), el("small", {}, b.sub)] : []))));
        where[b.id] = { x: x + w / 2 - W / 2, k: kOf(i), floor: fl, blk };
      });
      f.el = fl;
      world.append(fl);
    });
    const tokenIns = el("span");
    const token = bb("s3-token", 0, 0, "0px", el("b"), tokenIns);
    const trail = el("div", { class: "s3-trail" });
    world.append(trail, token);
    /* The way the token has come so far: one line per move, from box to box. Each line
       is two crossed strips, so it stays visible from the side and from above. */
    const drawTrail = () => {
      const stops = path.steps.slice(0, step + 1).map(s => where[s.at]).filter((b, i, a) => i === 0 || b !== a[i - 1]);
      trail.replaceChildren(...stops.slice(1).map((b, i) => {
        const a = stops[i], za = gap * a.k + BOX_H + 8, zb = gap * b.k + BOX_H + 8;
        const dx = b.x - a.x, dz = zb - za;
        const line = el("div", { class: "s3-line" }, el("i"));
        line.style.width = Math.hypot(dx, dz) + "px";
        line.style.transform = `translate3d(${a.x}px, 0, ${za}px) rotateY(${Math.atan2(-dz, dx)}rad)`;
        return line;
      }));
    };

    let rx = 62, rz = -32, gap = Math.round(Math.max(80, Math.min(180, 390 / (n - 1)))), path = scene.paths[0], step = 0;
    const setView = (x, z, anim) => {
      rx = Math.max(0, Math.min(88, x)); rz = z;
      fig.classList.toggle("s3-anim", !!anim);
      fig.style.setProperty("--rx", rx + "deg"); fig.style.setProperty("--rz", rz + "deg");
    };
    const gapIn = el("input", { type: "range", min: 50, max: 220, value: gap, "aria-label": T.s3gap });
    gapIn.addEventListener("input", () => { gap = +gapIn.value; fig.classList.remove("s3-anim"); fig.style.setProperty("--gap", gap + "px"); drawTrail(); });
    view.append(world, el("div", { class: "s3-tools" },
      el("button", { type: "button", onclick: () => setView(62, -32, true) }, "3D"),
      el("button", { type: "button", onclick: () => setView(84, 0, true) }, T.s3front),
      el("button", { type: "button", onclick: () => setView(0, 0, true) }, T.s3top),
      el("span", {}, T.s3gap), gapIn));

    const tabs = el("div", { class: "s3-bar", role: "tablist" });
    const prev = el("button", { type: "button", onclick: () => go(step - 1) }, "← " + T.s3prev);
    const next = el("button", { type: "button", onclick: () => go(step + 1) }, T.s3next + " →");
    function paint() {
      const s = path.steps[step], at = where[s.at];
      token.style.setProperty("--x", at.x + "px");
      token.style.setProperty("--y", "0px");
      token.style.setProperty("--z", `calc(var(--gap) * ${at.k} + ${BOX_H + 46}px)`);
      tokenIns.textContent = s.ins || "";
      drawTrail();
      Object.values(where).forEach(b => { b.blk.classList.remove("on", "lit"); b.floor.classList.remove("on"); });
      at.blk.classList.add("on"); at.floor.classList.add("on");
      (s.lit || []).forEach(id => where[id].blk.classList.add("lit"));
      $$("button", tabs).forEach(b => b.setAttribute("aria-pressed", b.dataset.id === path.id));
      prev.disabled = step === 0; next.disabled = step === path.steps.length - 1;
      text.innerHTML = info || `<small>${path.label} · ${T.s3step} ${step + 1} / ${path.steps.length}</small><p>${s.text}</p>`;
    }
    function go(i) {
      if (i < 0 || i >= path.steps.length) return;
      step = i; info = null; fig.classList.remove("s3-anim"); paint();
    }
    scene.paths.forEach(p => {
      const b = el("button", { type: "button", role: "tab", onclick: () => { path = p; step = 0; info = null; paint(); } }, p.label);
      b.dataset.id = p.id;
      tabs.append(b);
    });

    let drag = null;
    view.addEventListener("pointerdown", e => {
      if (e.target.closest(".s3-tools")) return;
      drag = { x: e.clientX, y: e.clientY, rx, rz, moved: false };
    });
    view.addEventListener("pointermove", e => {
      if (!drag) return;
      const dx = e.clientX - drag.x, dy = e.clientY - drag.y;
      if (!drag.moved && Math.abs(dx) + Math.abs(dy) < 5) return;
      if (!drag.moved) { drag.moved = true; view.setPointerCapture(e.pointerId); fig.classList.add("s3-drag"); }
      setView(drag.rx - dy * 0.4, drag.rz - dx * 0.4, false);
    });
    const drop = () => { drag = null; fig.classList.remove("s3-drag"); };
    view.addEventListener("pointerup", drop);
    view.addEventListener("pointercancel", drop);
    view.addEventListener("keydown", e => {
      const turn = { ArrowLeft: [0, 6], ArrowRight: [0, -6], ArrowUp: [6, 0], ArrowDown: [-6, 0] }[e.key];
      if (turn && e.shiftKey) { e.preventDefault(); setView(rx + turn[0], rz + turn[1], false); }
      else if (e.key === "ArrowRight" || e.key === " ") { e.preventDefault(); go(step + 1); }
      else if (e.key === "ArrowLeft") { e.preventDefault(); go(step - 1); }
    });
    new ResizeObserver(() => fig.style.setProperty("--zoom", Math.min(1, view.clientWidth / 940, view.clientHeight / 600))).observe(view);

    fig.style.setProperty("--gap", gap + "px");
    setView(rx, rz, false);
    $(".scene-plain", fig).remove();
    fig.prepend(tabs, view, el("div", { class: "s3-foot" }, prev, text, next));
    paint();
  });

  /* ---------------------------------------------------------------- search */
  const q = $("#q"), hits = $("#hits");
  let index = null, sel = -1;
  const load = () => index ? Promise.resolve() : new Promise(done => {
    const s = el("script", { src: `${root}assets/search-${lang}.js` });
    s.onload = () => { index = window.SEARCH.map(e => ({ ...e, lh: e.h.toLowerCase(), lt: e.t.toLowerCase() })); done(); };
    document.head.append(s);
  });
  const esc = s => s.replace(/[&<>"]/g, c => ({ "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;" }[c]));
  const markUp = (s, words) => words.reduce((acc, w) =>
    acc.replace(new RegExp(w.replace(/[.*+?^${}()|[\]\\]/g, "\\$&"), "gi"), m => `\u0001${m}\u0002`), s);
  const fin = s => esc(s).replaceAll("\u0001", "<mark>").replaceAll("\u0002", "</mark>");
  function run() {
    const words = q.value.toLowerCase().split(/\s+/).filter(w => w.length > 1);
    sel = -1;
    if (!words.length) { hits.hidden = true; return; }
    const found = [];
    for (const e of index) {
      let score = 0;
      for (const w of words) {
        const inH = e.lh.includes(w), at = e.lt.indexOf(w);
        if (!inH && at < 0) { score = 0; break; }
        score += (inH ? 10 : 0) + (at >= 0 ? 1 + Math.min(4, e.lt.split(w).length - 1) : 0);
      }
      if (score && words.length > 1) {
        const phrase = words.join(" ");
        score += (e.lh.includes(phrase) ? 30 : 0) + (e.lt.includes(phrase) ? 8 : 0);
      }
      if (score) found.push([score, e]);
    }
    found.sort((a, b) => b[0] - a[0]);
    hits.innerHTML = found.slice(0, 12).map(([, e]) => {
      const at = Math.max(0, e.lt.indexOf(words[0]) - 40);
      const snip = (at ? "… " : "") + e.t.slice(at, at + 130);
      return `<a href="${root}${esc(e.u)}"><small>${esc(e.p)}</small>${fin(markUp(e.h, words))}` +
             `<span class="snip">${fin(markUp(snip, words))}</span></a>`;
    }).join("") || `<p>${T.none}</p>`;
    hits.hidden = false;
  }
  q.addEventListener("focus", load);
  q.addEventListener("input", () => load().then(run));
  q.addEventListener("keydown", e => {
    const links = $$("a", hits);
    if (e.key === "ArrowDown" || e.key === "ArrowUp") {
      e.preventDefault();
      if (!links.length) return;
      sel = (sel + (e.key === "ArrowDown" ? 1 : -1) + links.length) % links.length;
      links.forEach((a, i) => a.classList.toggle("sel", i === sel));
      links[sel].scrollIntoView({ block: "nearest" });
    } else if (e.key === "Enter" && links.length) {
      location.href = links[Math.max(0, sel)].href;
    } else if (e.key === "Escape") { q.value = ""; hits.hidden = true; q.blur(); }
  });
  document.addEventListener("click", e => { if (!e.target.closest(".search")) hits.hidden = true; });
  addEventListener("keydown", e => {
    const typing = /^(INPUT|TEXTAREA|SELECT)$/.test(document.activeElement.tagName);
    if ((e.key === "/" && !typing) || (e.key === "k" && (e.ctrlKey || e.metaKey))) { e.preventDefault(); q.focus(); q.select(); }
  });
})();
