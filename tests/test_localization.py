import unittest

from src.localization import find_strings, mask, preserve, restore, substitute


class FormatTests(unittest.TestCase):
    def test_fdf_stringlist_round_trip(self):
        source = '\ufeffStringList {\r\n  KEY "This is %s.", // comment\r\n}\r\n'
        entries = find_strings("ui/framedef/globalstrings.fdf", source)
        self.assertEqual([("KEY", "This is %s.")], [(e.key, e.original) for e in entries])
        self.assertEqual(source, substitute(source, []))
        self.assertEqual(source.replace("This is %s.", "Đây là %s."),
                         substitute(source, [(entries[0], "Đây là %s.")]))

    def test_profile_leaves_ids_hotkeys_and_game_data(self):
        source = '[hfoo]\nName=Footman\nHotkey=F\nTip="Train |cffffcc00F|rootman"\nGold=135\n'
        entries = find_strings("units/humanunitstrings.txt", source)
        self.assertEqual([("hfoo", "Name"), ("hfoo", "Tip")],
                         [(e.object_id, e.key) for e in entries])
        self.assertEqual(source.replace("Footman", "Lính Bộ Binh"),
                         substitute(source, [(entries[0], "Lính Bộ Binh")]))

    def test_profile_separates_tiers_and_preserves_inner_comma(self):
        source = '[AHbz]\nUbertip="Damage, plus <AHbz,DataA1>.","More damage."\n'
        entries = find_strings("units/humanabilitystrings.txt", source)
        self.assertEqual(["Damage, plus <AHbz,DataA1>.", "More damage."],
                         [e.original for e in entries])

    def test_tokens_and_hotkeys(self):
        source = "|cffffcc00F|rootman: 12 damage, %s <hfoo,HP>|n"
        translated = "Lính Bộ Binh (|cffffcc00F|r): 12 sát thương, %s <hfoo,HP>|n"
        self.assertTrue(preserve(source, translated))
        percent_words = "Costs <AHbn,DataA1,%>% of mana and %d for %s."
        self.assertEqual(
            ["<AHbn,DataA1,%>", "%d", "%s"],
            __import__("src.localization", fromlist=["TOKENS"]).TOKENS.findall(percent_words),
        )
        self.assertTrue(preserve(percent_words, "Tốn <AHbn,DataA1,%>% năng lượng và %d cho %s."))
        self.assertFalse(preserve(percent_words, "Tốn <AHbn,DataA1,%> năng lượng và % cho %s."))
        for bad in (translated.replace("12", "13"), translated.replace("%s", "%d"),
                    translated.replace("|r", ""), translated.replace("F|r", "B|r"),
                    translated.replace("<hfoo,HP>", "<hfo2,HP>"),
                    translated + "\ufffd", translated + "\x00"):
            self.assertFalse(preserve(source, bad))

    def test_slk_updates_only_display_cells(self):
        source = ('ID;PWXL;N;E\r\nC;Y1;X1;K"ID"\r\nC;X2;K"Name"\r\n'
                  'C;X3;K"HP"\r\nC;Y2;X1;K"hfoo"\r\nC;X2;K"Footman"\r\nC;X3;K420\r\nE\r\n')
        entries = find_strings("units/unitui.slk", source)
        self.assertEqual([("hfoo", "Name")], [(e.object_id, e.key) for e in entries])
        self.assertEqual(source.replace("Footman", "Lính Bộ Binh"),
                         substitute(source, [(entries[0], "Lính Bộ Binh")]))

    def test_mask_and_restore_require_identical_tokens_in_order(self):
        source = "|cffffcc00F|r %s <hfoo,HP>|n 15%"
        masked, tokens = mask(source)
        self.assertEqual(source, restore(masked, tokens))
        with self.assertRaisesRegex(ValueError, "placeholder"):
            restore(masked.replace("⟦0⟧", "⟦1⟧"), tokens)

    def test_unicode_validators_reject_decomposed_accents(self):
        self.assertFalse(preserve("Settings", "Ca\u0300i đă\u0323t"))
        self.assertTrue(preserve("Settings", "Cài đặt"))

    def test_proper_names_and_research_hotkey_stay_outside_translation(self):
        source = "[Hamg]\nName=Archmage\nPropernames=Andromath,Landazar\nResearchhotkey=R\n"
        entries = find_strings("units/humanunitstrings.txt", source)
        self.assertEqual(["Name"], [entry.key for entry in entries])
        translate = substitute(source, [(entries[0], "Đại Pháp Sư")])
        self.assertIn("Propernames=Andromath,Landazar\nResearchhotkey=R\n", translate)
