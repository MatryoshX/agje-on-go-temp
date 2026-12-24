namespace Agje.Core;

public readonly record struct Rgb(byte R, byte G, byte B);

public sealed record Theme(
    string Name, Rgb Background, Rgb Accent, Rgb Sclera, Rgb IrisOuter, Rgb IrisInner, Rgb Pupil,
    Rgb Highlight, Rgb Outline, Rgb Ring, Rgb Ray, Rgb OrbAlt, Rgb BackgroundChars);

public static partial class Themes
{
    public const string Default = "Hinomaru";

    public static IReadOnlyList<string> EyeNames { get; } =
        ["Hinomaru", "Teal", "Amber", "Green", "Violet", "Red", "Sakura", "Ukiyo-e", "Matcha", "Sumi (mono)", "Washi (paper)", "Neon", "Gold", "Fuji", "Dusk"];

    public static IReadOnlyList<string> GlyphNames { get; } =
        ["Hinomaru", "Sakura", "Ukiyo-e", "Matcha", "Sumi (mono)", "Washi (paper)", "Neon", "Gold", "Fuji", "Dusk", "Sora", "Kohaku", "Wakaba", "Fujiiro", "Beni (red on paper)", "Ai (indigo on paper)"];
}
