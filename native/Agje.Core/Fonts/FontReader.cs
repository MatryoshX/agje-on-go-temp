using System.Buffers.Binary;
using System.Text;

namespace Agje.Core.Fonts;

public sealed record FontFace(int Index, string Family, string Style, IReadOnlySet<int> CodePoints);

// Reads only the "name" and "cmap" tables. Choices mirror fontTools, which the Python version uses,
// so that both versions list the same fonts.
public static class FontReader
{
    private const int MaxTableBytes = 32 * 1024 * 1024;
    private static readonly (int, int)[] CmapPreference =
        [(3, 10), (0, 6), (0, 4), (3, 1), (0, 3), (0, 2), (0, 1), (0, 0)];

    /// <summary>All readable faces of a font file. Broken files or faces are skipped.</summary>
    public static List<FontFace> ReadFaces(string path)
    {
        var faces = new List<FontFace>();
        try
        {
            using var file = File.OpenRead(path);
            var extension = Path.GetExtension(path).ToLowerInvariant();
            if (extension is not (".ttc" or ".otc"))
            {
                AddFace(faces, file, 0, 0, path);
                return faces;
            }
            var header = Read(file, 0, 12);
            if (!header.AsSpan(0, 4).SequenceEqual("ttcf"u8)) return faces;
            var count = checked((int)U32(header, 8));
            var offsets = Read(file, 12, checked(count * 4));
            for (var i = 0; i < count; i++) AddFace(faces, file, U32(offsets, i * 4), i, path);
        }
        catch (Exception e) when (IsBadFile(e))
        {
        }
        return faces;
    }

    private static bool IsBadFile(Exception e) => e is IOException or UnauthorizedAccessException
        or InvalidDataException or ArgumentException or OverflowException or IndexOutOfRangeException;

    private static void AddFace(List<FontFace> faces, Stream file, long start, int index, string path)
    {
        try
        {
            var header = Read(file, start, 12);
            if (U32(header, 0) is not (0x00010000 or 0x4F54544F or 0x74727565)) return;
            var records = Read(file, start + 12, U16(header, 4) * 16);
            byte[]? name = null, cmap = null;
            for (var i = 0; i < records.Length; i += 16)
            {
                var tag = Encoding.ASCII.GetString(records, i, 4);
                if (tag is not ("name" or "cmap")) continue;
                var table = Read(file, U32(records, i + 8), checked((int)U32(records, i + 12)));
                if (tag == "name") name = table;
                else cmap = table;
            }
            if (name is null || cmap is null) return;
            var family = First(DebugName(name, 16), DebugName(name, 1), Path.GetFileNameWithoutExtension(path));
            var style = First(DebugName(name, 17), DebugName(name, 2), "");
            if (style.ToLowerInvariant() is "regular" or "normal") style = "";
            faces.Add(new FontFace(index, family, style, BestCmap(cmap)));
        }
        catch (Exception e) when (IsBadFile(e))
        {
        }
    }

    private static string First(string? a, string? b, string fallback) =>
        !string.IsNullOrEmpty(a) ? a : !string.IsNullOrEmpty(b) ? b : fallback;

    // Windows English first, then Mac English, then the last record with this ID.
    private static string? DebugName(byte[] table, int nameId)
    {
        int count = U16(table, 2), storage = U16(table, 4);
        string? mac = null, any = null;
        for (var i = 0; i < count; i++)
        {
            var record = 6 + i * 12;
            if (U16(table, record + 6) != nameId) continue;
            int platform = U16(table, record), language = U16(table, record + 4);
            var encoding = platform == 1 ? Encoding.Latin1 : Encoding.BigEndianUnicode;
            var text = encoding.GetString(table, storage + U16(table, record + 10), U16(table, record + 8));
            any = text;
            if (platform == 3 && language == 0x409 && text.Length > 0) return text;
            if (platform == 1 && language == 0) mac ??= text;
        }
        return !string.IsNullOrEmpty(mac) ? mac : any;
    }

    private static HashSet<int> BestCmap(byte[] table)
    {
        var subtables = new Dictionary<(int, int), int>();
        for (var i = 0; i < U16(table, 2); i++)
        {
            var record = 4 + i * 8;
            subtables.TryAdd((U16(table, record), U16(table, record + 2)), checked((int)U32(table, record + 4)));
        }
        foreach (var key in CmapPreference)
        {
            if (subtables.TryGetValue(key, out var offset)) return CodePoints(table.AsSpan(offset));
        }
        return [];
    }

    private static HashSet<int> CodePoints(ReadOnlySpan<byte> t)
    {
        var set = new HashSet<int>();
        switch (U16(t, 0))
        {
            case 0:
                for (var c = 0; c < 256; c++)
                    if (t[6 + c] != 0) set.Add(c);
                break;
            case 4:
                Format4(t, set);
                break;
            case 6:
                for (var i = 0; i < U16(t, 8); i++)
                    if (U16(t, 10 + i * 2) != 0) set.Add(U16(t, 6) + i);
                break;
            case 12:
                Groups(t, set, sameGlyph: false);
                break;
            case 13:
                Groups(t, set, sameGlyph: true);
                break;
            default:
                throw new InvalidDataException("unsupported cmap format");
        }
        return set;
    }

    private static void Format4(ReadOnlySpan<byte> t, HashSet<int> set)
    {
        var segments = U16(t, 6) / 2;
        int ends = 14, starts = ends + segments * 2 + 2, deltas = starts + segments * 2;
        var offsets = deltas + segments * 2;
        for (var s = 0; s < segments - 1; s++) // the last segment is the 0xFFFF terminator
        {
            int start = U16(t, starts + s * 2), end = U16(t, ends + s * 2);
            int delta = U16(t, deltas + s * 2), rangeOffset = U16(t, offsets + s * 2);
            for (var c = start; c <= end; c++)
            {
                int glyph = c;
                if (rangeOffset != 0)
                {
                    glyph = U16(t, offsets + s * 2 + rangeOffset + (c - start) * 2);
                    if (glyph == 0) continue;
                }
                if (((glyph + delta) & 0xFFFF) != 0) set.Add(c);
            }
        }
    }

    private static void Groups(ReadOnlySpan<byte> t, HashSet<int> set, bool sameGlyph)
    {
        var count = checked((int)U32(t, 12));
        long lastEnd = 0;
        for (var i = 0; i < count; i++)
        {
            var group = 16 + i * 12;
            long start = U32(t, group), end = Math.Min(U32(t, group + 4), 0x10FFFF);
            var glyph = U32(t, group + 8);
            if (start > end || start < lastEnd) continue;
            lastEnd = end;
            if (glyph == 0)
            {
                if (sameGlyph) continue;
                start++;
            }
            for (var c = start; c <= end; c++) set.Add((int)c);
        }
    }

    private static byte[] Read(Stream file, long offset, int length)
    {
        if (length < 0 || length > MaxTableBytes || offset + length > file.Length)
            throw new InvalidDataException("table outside the file");
        var buffer = new byte[length];
        file.Position = offset;
        file.ReadExactly(buffer);
        return buffer;
    }

    private static int U16(ReadOnlySpan<byte> data, int at) => BinaryPrimitives.ReadUInt16BigEndian(data[at..]);

    private static uint U32(ReadOnlySpan<byte> data, int at) => BinaryPrimitives.ReadUInt32BigEndian(data[at..]);
}
