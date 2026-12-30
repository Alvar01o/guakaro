# SPDX-License-Identifier: GPL-2.0-or-later
"""Modern color themes, chosen for a terminal and grouped by their character.

A theme has to be readable to be here. guake/tests/test_themes.py checks that:

- The text has a contrast of at least 4.5 with the background, as WCAG AA asks for.
- The six colors can be read on it, and so can the gray of the comments and the suggestions.
- Red and green are clearly different: an error can not look like a success.

The colors are those of each project, from https://github.com/mbadolato/iTerm2-Color-Schemes (MIT)
at the commit 76947939522a9f595f907b032e9afc0f9ccdd3d1. Each theme belongs to its author.
"""

# The 16 colors of the terminal, the text and the background
_COLORS = {
    "cool": {
        "Catppuccin Macchiato": (
            "494d64 ed8796 a6da95 eed49f 8aadf4 f5bde6 8bd5ca b8c0e0 "
            "5b6078 f2a7b2 bde3b0 f4e3c1 adc5f7 f493da a5ded6 a5adcb "
            "cad3f5 24273a"
        ),
        "Catppuccin Mocha": (
            "45475a f38ba8 a6e3a1 f9e2af 89b4fa f5c2e7 94e2d5 bac2de "
            "585b70 f7aec2 c2ecbf fcd682 aeccfc f398da b1eae1 a6adc8 "
            "cdd6f4 1e1e2e"
        ),
        "Duskfox": (
            "393552 eb6f92 a3be8c f6c177 569fba c4a7e7 9ccfd8 e0def4 "
            "544d8a f083a2 b1d196 f9cb8c 65b1cd ccb1ed a6dae3 e2e0f7 "
            "e0def4 232136"
        ),
        "Iceberg Dark": (
            "1e2132 e27878 b4be82 e2a478 84a0c6 a093c7 89b8c2 c6c8d1 "
            "6b7089 e98989 c0ca8e e9b189 91acd1 ada0d3 95c4ce d2d4de "
            "c6c8d1 161821"
        ),
        "Kanagawa Wave": (
            "090618 c34043 76946a c0a36e 7e9cd8 957fb8 6a9589 c8c093 "
            "727169 e82424 98bb6c e6c384 7fb4ca 938aa9 7aa89f dcd7ba "
            "dcd7ba 1f1f28"
        ),
        "Night Owl": (
            "011627 ef5350 22da6e addb67 82aaff c792ea 21c7a8 ffffff "
            "575656 ef5350 22da6e ffeb95 82aaff c792ea 7fdbca ffffff "
            "d6deeb 011627"
        ),
        "Nightfox": (
            "393b44 c94f6d 81b29a dbc074 719cd6 9d79d6 63cdcf dfdfe0 "
            "575860 d16983 8ebaa4 e0c989 86abdc baa1e2 7ad5d6 e4e4e5 "
            "cdcecf 192330"
        ),
        "Poimandres": (
            "1a1e28 d0679d 5de4c7 fffac2 89ddff fcc5e9 add7ff ffffff "
            "a6accd d0679d 5de4c7 fffac2 add7ff fae4fc 89ddff ffffff "
            "a6accd 1a1e28"
        ),
        "Rose Pine": (
            "26233a eb6f92 31748f f6c177 9ccfd8 c4a7e7 ebbcba e0def4 "
            "6e6a86 eb6f92 31748f f6c177 9ccfd8 c4a7e7 ebbcba e0def4 "
            "e0def4 191724"
        ),
        "Rose Pine Moon": (
            "393552 eb6f92 3e8fb0 f6c177 9ccfd8 c4a7e7 ea9a97 e0def4 "
            "6e6a86 eb6f92 3e8fb0 f6c177 9ccfd8 c4a7e7 ea9a97 e0def4 "
            "e0def4 232136"
        ),
        "Tokyo Night": (
            "15161e f7768e 9ece6a e0af68 7aa2f7 bb9af7 7dcfff a9b1d6 "
            "414868 ff899d 9fe044 faba4a 8db0ff c7a9ff a4daff c0caf5 "
            "c0caf5 1a1b26"
        ),
        "Tokyo Night Storm": (
            "1d202f f7768e 9ece6a e0af68 7aa2f7 bb9af7 7dcfff a9b1d6 "
            "4e5575 ff899d 9fe044 faba4a 8db0ff c7a9ff a4daff c0caf5 "
            "c0caf5 24283b"
        ),
    },
    "neutral": {
        "Ayu Dark": (
            "11151c ea6c73 7fd962 f9af4f 53bdfa cda1fa 90e1c6 c7c7c7 "
            "686868 f07178 aad94c ffb454 59c2ff d2a6ff 95e6cb ffffff "
            "bfbdb6 0b0e14"
        ),
        "Carbonfox": (
            "282828 ee5396 25be6a 08bdba 78a9ff be95ff 33b1ff dfdfe0 "
            "484848 f16da6 46c880 2dc7c4 8cb6ff c8a5ff 52bdff e4e4e5 "
            "f2f4f8 161616"
        ),
        "GitHub Dark": (
            "2f3742 ff7b72 3fb950 d29922 58a6ff be8fff 39c5cf f0f6fc "
            "656c76 ffa198 56d364 e3b341 79c0ff d2a8ff 56d4dd ffffff "
            "f0f6fc 0d1117"
        ),
        "GitHub Dark Dimmed": (
            "2f3742 f47067 57ab5a c69026 539bf5 b083f0 39c5cf f0f6fc "
            "656c76 ff938a 6bc46d daaa3f 6cb6ff dcbdfb 56d4dd cdd9e5 "
            "d1d7e0 212830"
        ),
        "Horizon": (
            "000000 e95678 29d398 fab795 26bbd9 ee64ac 59e1e3 e5e5e5 "
            "666666 ec6a88 3fdaa4 fbc3a7 3fc4de f075b5 6be4e6 e5e5e5 "
            "d5d8da 1c1e26"
        ),
        "Moonfly": (
            "323437 ff5454 8cc85f e3c78a 80a0ff cf87e8 79dac8 c6c6c6 "
            "949494 ff5189 36c692 c6c684 74b2ff ae81ff 85dc85 e4e4e4 "
            "bdbdbd 080808"
        ),
        "One Dark Pro": (
            "3f4451 e05561 8cc265 d18f52 4aa5f0 c162de 42b3c2 d7dae0 "
            "4f5666 ff616e a5e075 f0a45d 4dc4ff de73ff 4cd1e0 e6e6e6 "
            "abb2bf 282c34"
        ),
        "Snazzy": (
            "000000 fc4346 50fb7c f0fb8c 49baff fc4cb4 8be9fe ededec "
            "555555 fc4346 50fb7c f0fb8c 49baff fc4cb4 8be9fe ededec "
            "ebece6 1e1f29"
        ),
    },
    "natural": {
        "Everblush": (
            "232a2d e57474 8ccf7e e5c76b 67b0e8 c47fd5 6cbfbf b3b9b8 "
            "464e50 ef7e7e 96d988 f4d67a 71baf2 ce89df 67cbe7 bdc3c2 "
            "dadada 141b1e"
        ),
        "Everforest Dark": (
            "7a8478 e67e80 a7c080 dbbc7f 7fbbb3 d699b6 83c092 f2efdf "
            "a6b0a0 f85552 8da101 dfa000 3a94c5 df69ba 35a77c fffbef "
            "d3c6aa 232a2e"
        ),
        "Flexoki Dark": (
            "100f0f d14d41 879a39 d0a215 4385be ce5d97 3aa99f 878580 "
            "575653 af3029 66800b ad8301 205ea6 a02f6f 24837b cecdc3 "
            "cecdc3 100f0f"
        ),
        "Gruvbox Material": (
            "141617 ea6926 c1d041 eecf75 6da3ec fd9bc1 fe9d6e ffffff "
            "4c4c4c d3573b c1d041 eecf75 2c86ff fd9bc1 92a5df ffffff "
            "d4be98 1d2021"
        ),
        "Terafox": (
            "2f3239 e85c51 7aa4a1 fda47f 5a93aa ad5c7c a1cdd8 ebebeb "
            "4e5157 eb746b 8eb2af fdb292 73a3b7 b97490 afd4de eeeeee "
            "e6eaea 152528"
        ),
    },
    "light": {
        "Catppuccin Latte": (
            "bcc0cc d20f39 40a02b df8e1d 1e66f5 ea76cb 179299 5c5f77 "
            "acb0be e7103f 46b02f e49931 3878f6 ef95d7 19a1a8 6c6f85 "
            "4c4f69 eff1f5"
        ),
        "Flexoki Light": (
            "100f0f af3029 66800b ad8301 205ea6 a02f6f 24837b 6f6e69 "
            "b7b5ac d14d41 879a39 d0a215 4385be ce5d97 3aa99f cecdc3 "
            "100f0f fffcf0"
        ),
        "GitHub Light": (
            "1f2328 cf222e 116329 4d2d00 0969da 8250df 1b7c83 59636e "
            "393f46 a40e26 1a7f37 633c01 218bff a475f9 3192aa 818b98 "
            "1f2328 ffffff"
        ),
        "Gruvbox Light": (
            "fbf1c7 cc241d 98971a d79921 458588 b16286 689d6a 7c6f64 "
            "928374 9d0006 79740e b57614 076678 8f3f71 427b58 3c3836 "
            "3c3836 fbf1c7"
        ),
        "Iceberg Light": (
            "dcdfe7 cc517a 668e3d c57339 2d539e 7759b4 3f83a6 33374c "
            "8389a3 cc3768 598030 b6662d 22478e 6845ad 327698 262a3f "
            "33374c e8e9ec"
        ),
        "Kanagawa Lotus": (
            "1f1f28 c84053 6f894e 77713f 4d699b b35b79 597b75 545464 "
            "8a8980 d7474b 6e915f 836f4a 6693bf 624c83 5e857a 43436c "
            "545464 f2ecbc"
        ),
        "One Half Light": (
            "383a42 e45649 50a14f c18401 0184bc a626a4 0997b3 bababa "
            "4f525e e06c75 98c379 d8b36e 61afef c678dd 56b6c2 ffffff "
            "383a42 fafafa"
        ),
        "Rose Pine Dawn": (
            "f2e9e1 b4637a 286983 ea9d34 56949f 907aa9 d7827e 575279 "
            "9893a5 b4637a 286983 ea9d34 56949f 907aa9 d7827e 575279 "
            "575279 faf4ed"
        ),
        "Tokyo Night Day": (
            "e9e9ed f52a65 587539 8c6c3e 2e7de9 9854f1 007197 6172b0 "
            "a1a6c5 ff4774 5c8524 a27629 358aff a463ff 007ea8 3760bf "
            "3760bf e1e2e7"
        ),
    },
}

COLLECTIONS = {
    collection: {
        name: ":".join(f"#{color}" for color in colors.split()) for name, colors in themes.items()
    }
    for collection, themes in _COLORS.items()
}
THEMES = {name: palette for themes in COLLECTIONS.values() for name, palette in themes.items()}
