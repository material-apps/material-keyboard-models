# Typing model binary format

Material Keyboard currently reads the HXTM v3 model format (extension
`.hextm`), described below. The planned replacement is the MTKB format
(extension `.mtkb`), keeping the same binary layout with a new magic header
and version; the exact magic value and version number are TBD and will be
decided in the format-rename slice.

All integer fields are little-endian. Let `N` be the word count, `B` the pair
count, `A` the alphabet count, and `L` the letter blob size in bytes.

## Header (28 bytes)

| Offset | Type | Meaning |
| --- | --- | --- |
| 0 | u32 | Magic `0x4d545848` (bytes `HXTM`) |
| 4 | u32 | Version `3` |
| 8 | u32 | Word count `N` (reader requires 1..250,000) |
| 12 | u32 | Pair count `B` (reader requires 0..2,000,000) |
| 16 | u32 | Letter blob bytes `L` (reader requires `L > 0`) |
| 20 | u32 | Alphabet count `A` (reader requires 1..250) |
| 24 | 4 x u8 | Language code, ASCII and zero-padded; stripped zero bytes must equal the language filename |

## Body

1. **Alphabet table** at offset 28, `A` entries of 8 bytes each:
   - `+0`: u32 Unicode scalar value (reader requires 1..65535)
   - `+4`: u8 letter code (1..`A`)
   - `+5`: u8 base letter code (1..`A`)
   - `+6`: u16 padding (ignored)
2. **Word offsets**: u32[`N + 1`] immediately after the alphabet table.
   They are offsets into the letter blob; the first is 0 and the last is
   `L` (validated). Word `w` occupies
   `blob[offset[w] .. offset[w + 1])`.
3. **Word costs**: u8[`N`], one per word. The byte stores
   `-ln(p) * 8`, clamped to 255; the reader decodes `byte * 0.125` nats.
   Up to 3 padding bytes follow to align the next table to 4 bytes.
4. **Pair row offsets**: u32[`N + 1`] starting at the next 4-byte boundary.
   Compressed-sparse-row offsets into the pair arrays, keyed by previous
   word; the first is 0 and the last is `B` (validated).
5. **Pair second-word ids**: u32[`B`] immediately after the row offsets.
   Each row is sorted ascending by second-word id, enabling binary search.
6. **Pair costs**: u8[`B`], one per pair, storing
   `-ln P(word | previous) * 8`, clamped to 255 (decoded as `byte * 0.125`
   nats).
7. **Letter blob**: u8[`L`] immediately after the pair costs. Each byte is a
   letter code (1..`A`). Words are sorted lexicographically by their letter
   code sequences; the reader's prefix/word search relies on this ordering.
   The file ends after the blob, and the blob size must match the file end.

The reader maps one model file of 1..32,000,000 bytes. Optional sidecar files
(`<language>.valid`, `<language>.capitals`, `<language>.spellings`) sit beside
the model and must end with a newline byte; they are not part of the binary
layout above.

## Planned format rename

- Extension: `.mtkb`
- Name: MTKB format
- Layout: unchanged from HXTM v3
- Magic header and version: **TBD**, to be decided in the later
  format-rename slice.
