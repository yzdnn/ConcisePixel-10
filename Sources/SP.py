
import tkinter as tk
from tkinter import filedialog, messagebox
from pathlib import Path
import re


def process_bdf(input_path, output_path):
    with open(input_path, "r", encoding="ascii") as f:
        lines = f.read().splitlines()

    output = []
    in_glyph = False
    in_bitmap = False
    glyph_count = 0
    errors = []

    bbx_pattern = re.compile(
        r"^BBX\s+(-?\d+)\s+(-?\d+)\s+(-?\d+)\s+(-?\d+)\s*$"
    )
    dwidth_pattern = re.compile(
        r"^DWIDTH\s+(-?\d+)\s+(-?\d+)\s*$"
    )

    glyph_bbx = None
    glyph_dwidth = None
    bitmap_rows = []
    glyph_lines = []

    def finish_glyph():
        nonlocal glyph_count

        if glyph_bbx is None or glyph_dwidth is None:
            errors.append("字形缺少 BBX 或 DWIDTH")
            return glyph_lines

        width, height, xoff, yoff = glyph_bbx

        if len(bitmap_rows) != height:
            errors.append(
                f"位图行数异常：预期 {height}，实际 {len(bitmap_rows)}"
            )
            return glyph_lines

        try:
            new_rows = []

            for row in bitmap_rows:
                if not re.fullmatch(r"[0-9A-Fa-f]+", row):
                    raise ValueError("非法位图数据")

                bits = format(
                    int(row, 16),
                    f"0{len(row) * 4}b"
                )

                if len(bits) < width:
                    raise ValueError("位图宽度不足")

                new_bits = bits[:width] + "0"
                new_bits += "0" * ((-len(new_bits)) % 8)

                new_rows.append(
                    format(
                        int(new_bits, 2),
                        f"0{len(new_bits)//4}X"
                    )
                )

            result = []

            for line in glyph_lines:
                match = bbx_pattern.match(line)
                dmatch = dwidth_pattern.match(line)

                if match:
                    result.append(
                        f"BBX {width + 1} {height} {xoff} {yoff}"
                    )
                elif dmatch:
                    result.append(
                        f"DWIDTH {glyph_dwidth[0] + 1} "
                        f"{glyph_dwidth[1]}"
                    )
                elif line == "BITMAP":
                    result.append(line)
                    result.extend(new_rows)
                else:
                    result.append(line)

            glyph_count += 1
            return result

        except Exception as e:
            errors.append(str(e))
            return glyph_lines

    for line in lines:
        if line.startswith("STARTCHAR"):
            in_glyph = True
            in_bitmap = False
            glyph_bbx = None
            glyph_dwidth = None
            bitmap_rows = []
            glyph_lines = [line]
            continue

        if in_glyph:
            if line == "BITMAP":
                in_bitmap = True
                glyph_lines.append(line)
                continue

            if line == "ENDCHAR":
                glyph_lines.append(line)
                output.extend(finish_glyph())
                in_glyph = False
                in_bitmap = False
                continue

            if in_bitmap:
                bitmap_rows.append(line)
                continue

            match = bbx_pattern.match(line)
            if match:
                glyph_bbx = tuple(map(int, match.groups()))

            match = dwidth_pattern.match(line)
            if match:
                glyph_dwidth = tuple(map(int, match.groups()))

            glyph_lines.append(line)
        else:
            output.append(line)

    if in_glyph:
        errors.append("存在未结束的字形")

    with open(output_path, "w", encoding="ascii", newline="\n") as f:
        f.write("\n".join(output) + "\n")

    return glyph_count, errors


def main():
    root = tk.Tk()
    root.withdraw()

    input_path = filedialog.askopenfilename(
        title="选择 BDF 文件",
        filetypes=[("BDF 字体文件", "*.bdf"), ("所有文件", "*.*")]
    )

    if not input_path:
        return

    input_path = Path(input_path)
    output_path = input_path.with_name(
        input_path.stem + "-SP.bdf"
    )

    try:
        count, errors = process_bdf(input_path, output_path)

        result = (
            f"处理完成！\n\n"
            f"成功处理：{count} 个字形\n"
            f"异常记录：{len(errors)} 条\n\n"
            f"输出文件：\n{output_path}"
        )

        if errors:
            error_path = output_path.with_suffix(".error.txt")
            error_path.write_text(
                "\n".join(errors),
                encoding="utf-8"
            )
            result += f"\n\n错误记录：\n{error_path}"

        messagebox.showinfo("处理结果", result)

    except Exception as e:
        messagebox.showerror("处理失败", str(e))


if __name__ == "__main__":
    main()
