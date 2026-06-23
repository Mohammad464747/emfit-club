import ast
import struct
import sys
from pathlib import Path


def read_po(path):
    messages = {}
    current_id = None
    current_str = None
    mode = None
    fuzzy = False

    def flush():
        nonlocal current_id, current_str, fuzzy
        if current_id is not None and current_str is not None and not fuzzy:
            messages[current_id] = current_str
        current_id = None
        current_str = None
        fuzzy = False

    for raw_line in path.read_text(encoding="utf-8").splitlines():
        line = raw_line.strip()
        if not line:
            flush()
            mode = None
            continue
        if line.startswith("#,") and "fuzzy" in line:
            fuzzy = True
            continue
        if line.startswith("#"):
            continue
        if line.startswith("msgid "):
            flush()
            current_id = ast.literal_eval(line[6:].strip())
            current_str = ""
            mode = "id"
            continue
        if line.startswith("msgstr "):
            current_str = ast.literal_eval(line[7:].strip())
            mode = "str"
            continue
        if line.startswith('"'):
            value = ast.literal_eval(line)
            if mode == "id":
                current_id += value
            elif mode == "str":
                current_str += value
    flush()
    return messages


def write_mo(messages, output_path):
    keys = sorted(messages)
    ids = b""
    strs = b""
    offsets = []
    for key in keys:
        msgid = key.encode("utf-8")
        msgstr = messages[key].encode("utf-8")
        offsets.append((len(msgid), len(ids), len(msgstr), len(strs)))
        ids += msgid + b"\0"
        strs += msgstr + b"\0"

    count = len(keys)
    keystart = 7 * 4
    valuestart = keystart + count * 8
    id_offset = valuestart + count * 8
    str_offset = id_offset + len(ids)

    output = [
        struct.pack("Iiiiiii", 0x950412DE, 0, count, keystart, valuestart, 0, 0),
    ]
    output.extend(struct.pack("ii", length, id_offset + offset) for length, offset, _, _ in offsets)
    output.extend(struct.pack("ii", length, str_offset + offset) for _, _, length, offset in offsets)
    output.append(ids)
    output.append(strs)
    output_path.write_bytes(b"".join(output))


def main():
    po_path = Path(sys.argv[1])
    mo_path = po_path.with_suffix(".mo")
    write_mo(read_po(po_path), mo_path)
    print(f"compiled {po_path} -> {mo_path}")


if __name__ == "__main__":
    main()
