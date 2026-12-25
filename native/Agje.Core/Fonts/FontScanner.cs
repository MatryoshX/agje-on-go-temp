using System.Text.Json;
using System.Text.RegularExpressions;

namespace Agje.Core.Fonts;

/// <summary>A usable Japanese font. Kana and Kanji are coverage fractions (0..1).</summary>
public sealed record FontInfo(string Path, int Index, string Family, string Style, double Kana, double Kanji)
{
    public string Name => $"{Family} {Style}".Trim();

    public int KanjiPercent => (int)Math.Round(Kanji * 100);

    public string Label => $"{Name}  ({KanjiPercent}% kanji)";
}

public static partial class FontScanner
{
    private static readonly string[] Extensions = [".ttf", ".otf", ".ttc", ".otc"];

    // CJK variants for Korea/China include kana but are not Japanese fonts.
    [GeneratedRegex(@"(^|[\s_-])(SC|TC|HK|KR|CN|TW|HC)$", RegexOptions.IgnoreCase | RegexOptions.CultureInvariant)]
    private static partial Regex NonJapanese();

    /// <summary>System folders, the repo's fonts/ folder and the folders listed in ~/.agje/config.json.</summary>
    public static List<string> DefaultDirectories()
    {
        var home = Environment.GetFolderPath(Environment.SpecialFolder.UserProfile);
        List<string> directories = OperatingSystem.IsWindows()
            ?
            [
                System.IO.Path.Combine(Environment.GetEnvironmentVariable("WINDIR") ?? @"C:\Windows", "Fonts"),
                System.IO.Path.Combine(
                    Environment.GetFolderPath(Environment.SpecialFolder.LocalApplicationData),
                    "Microsoft", "Windows", "Fonts"),
            ]
            :
            [
                "/usr/share/fonts", "/usr/local/share/fonts",
                System.IO.Path.Combine(home, ".fonts"), System.IO.Path.Combine(home, ".local/share/fonts"),
            ];
        for (var up = new DirectoryInfo(AppContext.BaseDirectory); up is not null; up = up.Parent)
        {
            var fonts = System.IO.Path.Combine(up.FullName, "fonts");
            if (!File.Exists(System.IO.Path.Combine(fonts, "README.md"))) continue;
            directories.Add(fonts);
            break;
        }
        directories.AddRange(ExtraDirectories(System.IO.Path.Combine(home, ".agje", "config.json")));
        return directories.Where(Directory.Exists).Select(System.IO.Path.GetFullPath).Distinct().ToList();
    }

    private static List<string> ExtraDirectories(string config)
    {
        try
        {
            using var json = JsonDocument.Parse(File.ReadAllText(config));
            return json.RootElement.GetProperty("extra_font_dirs").EnumerateArray()
                .Select(e => e.GetString()).OfType<string>().Where(s => s.Length > 0).ToList();
        }
        catch (Exception e) when (e is IOException or UnauthorizedAccessException or JsonException
            or KeyNotFoundException or InvalidOperationException)
        {
            return [];
        }
    }

    /// <summary>Fonts and .ttc faces with hiragana and katakana, one entry per family and style.</summary>
    public static List<FontInfo> Scan(IEnumerable<string> directories)
    {
        var options = new EnumerationOptions
        {
            RecurseSubdirectories = true,
            IgnoreInaccessible = true,
            AttributesToSkip = 0, // Windows marks some fonts hidden or system
        };
        var files = new SortedSet<string>(StringComparer.Ordinal);
        foreach (var directory in directories.Where(Directory.Exists))
        {
            files.UnionWith(Directory.EnumerateFiles(directory, "*", options)
                .Where(f => Extensions.Contains(System.IO.Path.GetExtension(f).ToLowerInvariant())));
        }

        var unique = new Dictionary<(string, string), FontInfo>();
        foreach (var file in files)
        {
            foreach (var face in FontReader.ReadFaces(file))
            {
                var kana = (Coverage(face, CharacterSets.Hiragana) + Coverage(face, CharacterSets.Katakana)) / 2;
                if (kana < 0.9 || NonJapanese().IsMatch(face.Family.Trim())) continue;
                var kanji = Coverage(face, CharacterSets.Joyo + CharacterSets.Jinmei);
                unique.TryAdd(
                    (face.Family.ToLowerInvariant(), face.Style.ToLowerInvariant()),
                    new FontInfo(file, face.Index, face.Family, face.Style, kana, kanji));
            }
        }
        return unique.OrderBy(p => p.Key.Item1, StringComparer.Ordinal)
            .ThenBy(p => p.Key.Item2, StringComparer.Ordinal)
            .Select(p => p.Value).ToList();
    }

    private static double Coverage(FontFace face, string characters)
    {
        var total = 0;
        var found = 0;
        foreach (var rune in characters.EnumerateRunes())
        {
            total++;
            if (face.CodePoints.Contains(rune.Value)) found++;
        }
        return (double)found / total;
    }
}
