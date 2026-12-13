# Character table for Duel Masters 1 (GBA, AA9J). Codes 0x00-0xFF: same table as Duel Masters 2/3 (copied from the DM3
# project, checked against DM1's 8x8 font at ROM 0x2DA53C and 16x16 font at 0x2D649C).
# DM1 8x8 font: 0x1A-0x1F are civilization icons (1A Light, 1B Water, 1C Darkness, 1D Fire, 1E+1F Nature, two cells);
# they decode as ゔ ♪ _ ‾ [1E][1F] here (kept for the exact round trip).
# Original DM3 note: read from the 8x8 font at ROM 0x1A6AFC (code N -> 0x1A6AFC + N*8).
# Single bytes 0x00-0xEF are glyph codes. 0xF0 xx = literal glyph code xx (needed for codes >= 0xF0).
# 0xF1/0xF2/0xF3 xx = codes 0x100+xx / 0x200+xx / 0x300+xx (used by another font mode; not in the 8x8 font).
# Bytes 0xF4-0xFF (except F0-F3) are control codes.
rows = {
 0x00: "　がぎぐげござじずぜぞだぢづでど",
 0x10: "ばびぶべぼぱぴぷぺぽゔ♪_‾  ",
 0x20: " !\"▼♡%&'()*+、ー./",
 0x30: "0123456789:▶ =~?",
 0x40: " ABCDEFGHIJKLMNO",
 0x50: "PQRSTUVWXYZαβγδ ",
 0x60: " あいうえおかきくけこさしすせそ",
 0x70: "たちつてとなにぬねのはひふへほま",
 0x80: "みむめもやゆよらりるれろわん「」",
 0x90: "      をぁぃぅぇぉゃゅょっ",
 0xA0: "    ‥・ヲァィゥェォャュョッ",
 0xB0: " アイウエオカキクケコサシスセソ",
 0xC0: "タチツテトナニヌネノハヒフヘホマ",
 0xD0: "ミムメモヤユヨラリルレロワンガギ",
 0xE0: "グゲゴザジズゼゾダヂヅデドバビブ",
 0xF0: "ベボパピプペポヴ        ",
}
T = {}
for base, s in rows.items():
    assert len(s) == 16, (hex(base), len(s))
    for i, c in enumerate(s):
        T[base + i] = c
# Codes 0x100-0x3FF: 12x16 font at ROM 0x176AFC (96 bytes/glyph, 4bpp, ink = color 15).
# Transcribed by eye from rendered glyphs; entries marked with ? in comments are uncertain.
K = {}
def _put(start, s):
    for i, c in enumerate(s):
        if c != "_": K[start + i] = c
_put(0x100, "_光水闇火自然光___浄化天_守")
_put(0x110, "_者真理伝_師黄昏月予言__使_")
_put(0x120, "追_大気_玉_____単丸___")
_put(0x130, "一角魚狩____子_黒____滅")   # 0x132 魚?
_put(0x140, "___虫___凶_切_怒_勇__")
_put(0x150, "_神_走超砲手強___撃必殺不死")
_put(0x160, "身男_____人戦____暴__")
_put(0x170, "白__金_無敵青___鉄_炎星_")
_put(0x180, "__竜__力晴魔巨____欲__")
_put(0x190, "機__突_長小技_動念_地猛攻拳")
_put(0x1A0, "___流____電____闘__")
_put(0x1B0, "悪_邪剣_断_灼熱波野郎___明")
_put(0x1C0, "逆転面深緑方陣____飛翔修復_")
_put(0x1D0, "___速___妃___偽__車呪")
_put(0x1E0, "契約___応_発_高_札勝舞凰城")
_put(0x1F0, "____山__透蛇美羅_太中紗雪")
_put(0x200, "_____魂壁__刹冥__幻__")
_put(0x210, "___体___再誕森___界__")
_put(0x220, "______________生鬼")
_put(0x230, "_怪____幽_歯____法__")
_put(0x240, "秘要___宝箱恵_惑盗____獄")
_put(0x250, "_牛次三国愛善利先優殿回通信編分")
_put(0x260, "相枚数時間選文召喚進後")
K.update({0x26B:"クリ",0x26C:"ー",0x26D:"チャ",0x26E:"ー",0x26F:"バト",0x270:"ル",0x271:"ゾー",0x272:"ン",
          0x273:"マ",0x274:"ナ",0x275:"ゾー",0x276:"ン",0x277:"何",0x278:"・",0x27C:"へ",0x27D:"ヽ",0x27E:"↺"})
_put(0x280, "☺負敗能上対設定確認退入_全接続")
_put(0x290, "第準決々意墓新種族見亜同☹☺引結")
_put(0x2A0, "沈黙爆石臼焔漁槌楽四衆下問行赤助")
_put(0x2B0, "安連田______夢_密_万番世")
_put(0x2C0, "__果実___開_日向_女怖_重")
_put(0x2D0, "_衛髪_____壊______特")
_put(0x2E0, "__________👁想今週匠吉")
_put(0x2F0, "的破防御量級友達専用弱目前年当急")
_put(0x300, "様弟会毎春戻話完成記最名部本__")
_put(0x310, "_式可性少外歩物二賞私思研究所聞")
_put(0x320, "答球頭科学幕考収状説心代交北酔初")
_put(0x330, "順鳥品街訓売得組号待由論派罪軽口")
_put(0x340, "那規律翻過")



# Duel Masters 1: kanji 0x101-0x204 transcribed from DM1's 16x16 font (0x2D649C, 32 bytes/glyph, 517 glyphs).
# Agrees with the DM3 table above wherever both have a glyph, except 0x12B (DM1 弾, DM3 単); DM1 values win.
_DM1 = {0x100: "_光水闇火自然光輪精霊浄化天空守", 0x110: "護者真理伝道師黄昏月予言希望使徒",
        0x120: "追跡大気紅玉草預翡翠樹弾丸雷碧蒼", 0x130: "一角魚狩猟混沌獅子暗黒騎士妖姫滅",
        0x140: "影腐食虫嘲嘆捕凶汚切裂怒爆勇放浪", 0x150: "銃神兵走超砲手強襲掃討撃必殺不死",
        0x160: "身男爵喧嘩屋職人戦咆哮刺群暴毒吐", 0x170: "白銀牙金翼無敵青銅鎧鋼鉄鎚炎星海",
        0x180: "暁閃竜巻磁力晴魔巨将煙獣貪欲卵胞", 0x190: "機装甲突総長小技鳴動念仏地猛攻拳",
        0x1A0: "跳躍斧流聖雲堅牢電求線花陽闘絶憎", 0x1B0: "悪乱邪剣泥断伯灼熱波野郎奇昆夜明",
        0x1C0: "逆転面深緑方陣激昂彗王飛翔修復弓", 0x1D0: "風琥珀速鎮圧骨妃荒廃鎖偽屑汽車呪",
        0x1E0: "契約岩僧双応援発孤高願札勝舞凰城", 0x1F0: "西園寺猿山武志透蛇美羅古太中紗雪",
        0x200: "粛正朗汗清"}
for _b, _s in _DM1.items():
    for _i, _c in enumerate(_s):
        if _c != "_": K[_b + _i] = _c
