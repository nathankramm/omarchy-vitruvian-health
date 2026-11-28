.pragma library

// The engine's colors for an item (D204): the window or popup it sits in names them `vitruvianTheme` (the
// card's theme). null before the first card, and the theme's own colors paint meanwhile.
function of(item) {
    for (let p = item; p; p = p.parent) {
        if (p.vitruvianTheme !== undefined)
            return p.vitruvianTheme;
    }
    return null;
}

// true where `color` is the attention color of a theme that paints it as its text (a gray theme): the words are set
// in bold too, so they still stand apart (round 37, R30-F-5)
function cue(item, color) {
    const theme = of(item);
    return theme !== null && theme.attention_cue === true && Qt.colorEqual(color, theme.attention);
}
