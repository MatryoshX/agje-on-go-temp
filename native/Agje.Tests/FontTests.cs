using System.Buffers.Binary;
using System.Text;
using Agje.Core.Fonts;

// Builds tiny font files (name and cmap tables only), so the tests need no installed font.
internal static class FontTests
{
    public static void Run(Action<bool, string> check)
    {
        var folder = Directory.CreateTempSubdirectory("agje").FullName;
        try
        {
            File.WriteAllBytes(Path.Combine(folder, "a.ttf"), Font("Uji Sans", "Regular", 0x3000, 0x30FF));
            File.WriteAllBytes(Path.Combine(folder, "b.ttf"), Font("Uji Sans", "Regular", 0x3000, 0x9FFF));
            File.WriteAllBytes(Path.Combine(folder, "c.ttf"), Font("Uji Sans KR", "Bold", 0x3000, 0x30FF));
            File.WriteAllBytes(Path.Combine(folder, "d.ttf"), Font("Uji Latin", "Bold", 0x20, 0x7E));
            File.WriteAllText(Path.Combine(folder, "e.ttf"), "bukan font");
            File.WriteAllBytes(Path.Combine(folder, "f.ttc"), Font("Uji Potong", "Bold", 0x3000, 0x30FF)[..20]);

            var fonts = FontScanner.Scan([folder]);
            check(fonts is [{ Name: "Uji Sans", Kana: 1, Kanji: 0 }],
                "saring: non-kana, varian KR, dan berkas rusak dibuang; duplikat digabung");
            check(fonts is [var first] && first.Path.EndsWith("a.ttf"), "duplikat memakai jalur pertama");
        }
        finally
        {
            Directory.Delete(folder, recursive: true);
        }
    }

    private static byte[] Font(string family, string style, int first, int last)
    {
        var strings = new[] { family, style }.Select(Encoding.BigEndianUnicode.GetBytes).ToArray();
        var name = new List<byte>();
        U16(name, 0, 2, 30);
        U16(name, 3, 1, 0x409, 1, strings[0].Length, 0);
        U16(name, 3, 1, 0x409, 2, strings[1].Length, strings[0].Length);
        name.AddRange(strings.SelectMany(s => s));

        var cmap = new List<byte>();
        U16(cmap, 0, 1, 3, 10);
        U32(cmap, 12);
        U16(cmap, 12, 0);
        U32(cmap, 28, 0, 1, (uint)first, (uint)last, 1);

        var font = new List<byte>();
        U32(font, 0x00010000);
        U16(font, 2, 0, 0, 0);
        const int start = 12 + 2 * 16;
        font.AddRange("cmap"u8.ToArray());
        U32(font, 0, start, (uint)cmap.Count);
        font.AddRange("name"u8.ToArray());
        U32(font, 0, (uint)(start + cmap.Count), (uint)name.Count);
        return [.. font, .. cmap, .. name];
    }

    private static void U16(List<byte> to, params int[] values)
    {
        var two = new byte[2];
        foreach (var value in values)
        {
            BinaryPrimitives.WriteUInt16BigEndian(two, (ushort)value);
            to.AddRange(two);
        }
    }

    private static void U32(List<byte> to, params uint[] values)
    {
        var four = new byte[4];
        foreach (var value in values)
        {
            BinaryPrimitives.WriteUInt32BigEndian(four, value);
            to.AddRange(four);
        }
    }
}
