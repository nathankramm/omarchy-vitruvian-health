.pragma library

// The window's zoom for an item (round 32: Ctrl + and Ctrl −): the window names it `vitruvianZoom`, from the card.
// The bar, its dropdown and the hover card name none, so they stay at 1.
function of(item) {
    for (let p = item; p; p = p.parent) {
        if (p.vitruvianZoom !== undefined)
            return p.vitruvianZoom;
    }
    return 1;
}

// the item that names the zoom: the window's content, where a view hears a step coming (round 34b); null in the bar
function scope(item) {
    for (let p = item; p; p = p.parent) {
        if (p.vitruvianZoom !== undefined)
            return p;
    }
    return null;
}

// the narrowest window every view fits whole at 100%: a zoom past this width's room is held to it (round 33, M22)
var FIT_WIDTH = 630;
// and the shortest that leaves a view room under the header, three rows high in a 640 px quarter tile: past this
// height's room the zoom is held too (round 38, F-3: at 150% in 640 x 346 the Plan tab had no height left)
var FIT_HEIGHT = 280;

// a Style size, zoomed for the window the item sits in: whole pixels, never under 1 for a size above 0
function px(item, size) {
    const zoomed = Math.round(size * of(item));
    return size > 0 ? Math.max(1, zoomed) : zoomed;
}
