"""The plan's first pass (D188, D199): the browser lays the page out and leaves its content's height, and the
engine makes the page that tall, so the plan prints on one page. The engine chooses; the browser only measures
and prints."""

import re

# the first pass leaves the body's height in its data-height. A face from a style sheet loads in its own time,
# and a dump can come first; this one turns the page's own bundled faces into FontFaces from their bytes, which
# load at once, so it measures with the print's type, in step, or not at all
MEASURE = """<script>
(function () {
  var faces = [];
  Array.prototype.forEach.call(document.styleSheets, function (sheet) {
    Array.prototype.forEach.call(sheet.cssRules, function (rule) {
      if (!(rule instanceof CSSFontFaceRule)) return;
      var data = /base64,([A-Za-z0-9+\\/=]+)/.exec(rule.style.getPropertyValue("src"));
      if (!data) return;
      var bytes = Uint8Array.from(atob(data[1]), function (c) { return c.charCodeAt(0); });
      var family = rule.style.getPropertyValue("font-family").replace(/"/g, "");
      var face = new FontFace(family, bytes, {weight: rule.style.getPropertyValue("font-weight")});
      document.fonts.add(face);
      faces.push(face);
    });
  });
  if (!faces.length || faces.some(function (face) { return face.status !== "loaded"; })) return;
  document.body.setAttribute("data-height", document.body.getBoundingClientRect().height);
})();
</script>"""
HEIGHT = re.compile(r'<body[^>]* data-height="([0-9]+(?:\.[0-9]+)?)"')


def read(dom):
    """The content's height in CSS pixels from the first pass's page; None when the browser left none."""
    found = HEIGHT.search(dom or "")
    height = float(found.group(1)) if found else 0
    return height or None
