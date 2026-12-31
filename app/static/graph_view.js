// Argument graph with Cytoscape.js (argument-graph/design.md 5.4).
// Nodes show short labels (P1 = Pro, C1 = Con); the full text is in the key next to the graph.
// Text is passed as data and shown with textContent, never as HTML (REQ-NFR-10).
// Pro and Con differ by shape and letter, support and attack by line style and sign, not color alone (REQ-ARG-16).
(function () {
  "use strict";
  var dialog = document.getElementById("close-dialog");
  if (dialog) {
    document.getElementById("close-open").addEventListener("click", function () { dialog.showModal(); });
    document.getElementById("close-cancel").addEventListener("click", function () { dialog.close(); });
  }

  // Composer: live relation preview and character counter.
  var target = document.getElementById("c-target");
  var relBox = document.getElementById("c-rel");
  var text = document.getElementById("c-text");
  var count = document.getElementById("c-count");
  function updatePreview() {
    if (!target || !relBox) { return; }
    var opt = target.options[target.selectedIndex];
    var rel = opt.getAttribute("data-rel");
    var isClaim = target.selectedIndex === 0;
    var name = isClaim ? null : opt.textContent.split(" · ")[0];
    var tag = relBox.querySelector(".tag");
    tag.className = "tag rel " + rel.toLowerCase();
    tag.textContent = rel === "SUPPORT" ? "＋ תומך" : "✕ תוקף";
    relBox.querySelector("span:last-child").textContent = "הטיעון שלך " + (rel === "SUPPORT"
      ? (isClaim ? "יתמוך בטענה המרכזית" : "יתמוך ב-" + name)
      : (isClaim ? "יתקוף את הטענה המרכזית" : "יתקוף את " + name));
  }
  if (target) { target.addEventListener("change", updatePreview); }
  if (text && count) { text.addEventListener("input", function () { count.textContent = text.value.length + " / 500"; }); }

  var dataEl = document.getElementById("graph-data");
  var box = document.getElementById("graph");
  if (!dataEl || !box || typeof cytoscape === "undefined") { return; }
  var data = JSON.parse(dataEl.textContent);
  var side = { PRO: "בעד", CON: "נגד" };
  var rel = { SUPPORT: "תומך", ATTACK: "תוקף" };
  var fmt = function (s) { return (s === null || s === undefined) ? "" : "\n" + s.toFixed(2); };
  var info = {};
  var claimId = "n" + data.claim.id;
  var els = [{ data: { id: claimId, kind: "claim",
    label: "טענה מרכזית" + (data.claim.strength !== null && data.claim.strength !== undefined ? "  " + data.claim.strength.toFixed(3) : "") } }];
  info[claimId] = { title: "טענה מרכזית", text: data.claim.text, meta: "" };
  var labelOf = {};
  data.arguments.forEach(function (a) { labelOf[a.id] = a.label; });
  data.arguments.forEach(function (a) {
    var id = "n" + a.id;
    els.push({ data: { id: id, kind: a.side.toLowerCase(), label: a.label + fmt(a.strength) } });
    els.push({ data: { id: "e" + a.id, source: id, target: "n" + a.target_id,
      label: a.relation === "SUPPORT" ? "+" : "−", rel: a.relation.toLowerCase() } });
    var to = a.target_id === data.claim.id ? "הטענה המרכזית" : labelOf[a.target_id];
    info[id] = { title: a.label + " · " + side[a.side] + " · " + rel[a.relation] + " " + to,
      text: a.text, meta: a.author.display_name + ("base_weight" in a ? " · משקל " + a.base_weight.toFixed(2) : "")
        + (a.strength !== null && a.strength !== undefined ? " · חוזק " + a.strength.toFixed(3) : "") };
  });

  var font = '"Segoe UI", "Noto Sans Hebrew", Arial, sans-serif';
  var cy = cytoscape({
    container: box, elements: els, wheelSensitivity: 0.25, minZoom: 0.3, maxZoom: 3,
    style: [
      { selector: "node", style: {
          "label": "data(label)", "text-wrap": "wrap", "font-family": font, "font-size": 13, "font-weight": "bold",
          "text-valign": "center", "text-halign": "center", "width": 54, "height": 54, "border-width": 3,
          "transition-property": "opacity, border-width", "transition-duration": "150ms" } },
      { selector: "node[kind = 'claim']", style: {
          "shape": "round-rectangle", "width": 200, "height": 52, "background-color": "#312e81", "color": "#ffffff",
          "border-color": "#a5b4fc", "font-size": 14 } },
      { selector: "node[kind = 'pro']", style: {
          "shape": "ellipse", "background-color": "#eff6ff", "border-color": "#1d4ed8", "color": "#1e3a8a" } },
      { selector: "node[kind = 'con']", style: {
          "shape": "hexagon", "background-color": "#fff7ed", "border-color": "#b45309", "color": "#7c2d12", "width": 58 } },
      { selector: "edge", style: {
          "label": "data(label)", "font-size": 14, "font-weight": "bold", "font-family": font,
          "curve-style": "taxi", "taxi-direction": "vertical", "width": 2.5, "arrow-scale": 1.1,
          "text-background-color": "#ffffff", "text-background-opacity": 1, "text-background-padding": 2,
          "text-background-shape": "round-rectangle", "text-border-width": 1.5, "text-border-opacity": 1,
          "transition-property": "opacity", "transition-duration": "150ms" } },
      { selector: "edge[rel = 'support']", style: {
          "line-color": "#047857", "target-arrow-color": "#047857", "target-arrow-shape": "triangle",
          "line-style": "solid", "color": "#047857", "text-border-color": "#047857" } },
      { selector: "edge[rel = 'attack']", style: {
          "line-color": "#b91c1c", "target-arrow-color": "#b91c1c", "target-arrow-shape": "tee",
          "line-style": "dashed", "line-dash-pattern": [6, 4], "color": "#b91c1c", "text-border-color": "#b91c1c" } },
      { selector: ".faded", style: { "opacity": 0.15 } },
      { selector: "node:selected", style: { "border-color": "#7c3aed", "border-width": 5 } }
    ],
    layout: { name: "breadthfirst", directed: false,  // edges point to the target; levels follow connectivity
              roots: [claimId], spacingFactor: 0.95, padding: 28, avoidOverlap: true, animate: false }
  });
  cy.ready(function () {
    if (cy.zoom() > 1.1) { cy.zoom(1.1); cy.center(); }  // a debate with few nodes must not fill the box with one giant node
    window.graphReady = true;
  });

  var panelTitle = document.querySelector("#graph-panel .selected h3");
  var panelText = document.getElementById("graph-panel-text");
  var keyItems = Array.prototype.slice.call(document.querySelectorAll(".key-item"));
  function select(id) {
    var n = cy.getElementById(id);
    if (n.empty()) { return; }
    cy.elements().addClass("faded").unselect();
    n.closedNeighborhood().removeClass("faded");
    n.select();
    var i = info[id];
    panelTitle.textContent = i.title;  // textContent: never parsed as HTML
    panelText.textContent = i.text + (i.meta ? "\n— " + i.meta : "");
    panelText.style.whiteSpace = "pre-line";
    panelText.className = "";
    keyItems.forEach(function (k) {
      var on = k.getAttribute("data-node") === id;
      k.classList.toggle("active", on);
      if (on) { k.scrollIntoView({ block: "nearest" }); }
    });
    if (target) {  // pre-select the node as the target of a new argument
      var value = id.slice(1);
      for (var j = 0; j < target.options.length; j++) {
        if (target.options[j].value === value) { target.selectedIndex = j; updatePreview(); }
      }
    }
  }
  cy.on("tap", "node", function (evt) { select(evt.target.id()); });
  cy.on("tap", function (evt) {
    if (evt.target === cy) { cy.elements().removeClass("faded").unselect(); keyItems.forEach(function (k) { k.classList.remove("active"); }); }
  });
  keyItems.forEach(function (k) { k.addEventListener("click", function () { select(k.getAttribute("data-node")); }); });

  var center = function () { return { x: box.clientWidth / 2, y: box.clientHeight / 2 }; };
  document.getElementById("graph-fit").addEventListener("click", function () { cy.elements().removeClass("faded"); cy.fit(undefined, 28); });
  document.getElementById("graph-zoom-in").addEventListener("click", function () { cy.zoom({ level: cy.zoom() * 1.2, renderedPosition: center() }); });
  document.getElementById("graph-zoom-out").addEventListener("click", function () { cy.zoom({ level: cy.zoom() / 1.2, renderedPosition: center() }); });
})();