using Agje.Core;

var failed = 0;

void Check(bool ok, string name)
{
    Console.WriteLine($"{(ok ? "[OK]" : "[GAGAL]"),-8}{name}");
    failed += ok ? 0 : 1;
}

Check(CharacterSets.Hiragana.Length == 46 && CharacterSets.Katakana.Length == 46, "46 hiragana dan 46 katakana");
Check(CharacterSets.Joyo.Length == 2136 && CharacterSets.Jinmei.Length == 862, "2136 joyo dan 862 jinmeiyo");
Check(CharacterSets.Joyo.Distinct().Count() == 2136, "joyo tanpa duplikat");

var names = Themes.All.Select(t => t.Name).ToHashSet();
Check(names.Count == Themes.All.Count, "nama tema unik");
Check(Themes.EyeNames.Concat(Themes.GlyphNames).All(names.Contains), "semua nama tema per desain tersedia");
Check(names.Contains(Themes.Default), "tema bawaan tersedia");
Check(Themes.All.Single(t => t.Name == Themes.Default).Accent == new Rgb(188, 0, 45), "aksen bawaan #BC002D");

var random = new SeededRandom(0);
Check(random.NextUInt64() == 0xE220A8397B1DCDAF && random.NextUInt64() == 0x6E789E6AA1B965F4, "urutan SplitMix64 baku");
var (a, b) = (new SeededRandom(7), new SeededRandom(7));
Check(Enumerable.Range(0, 1000).All(_ => a.NextDouble() is var x && x == b.NextDouble() && x is >= 0 and < 1), "seed sama, hasil sama");

return failed == 0 ? 0 : 1;
