import os
import sys

ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), ".."))
if ROOT not in sys.path:
    sys.path.insert(0, ROOT)


def load_env():
    """Tiny .env loader (no dependency). Real env vars win."""
    p = os.path.join(ROOT, ".env")
    if not os.path.exists(p):
        return
    for line in open(p, encoding="utf-8"):
        line = line.strip()
        if line and not line.startswith("#") and "=" in line:
            k, v = line.split("=", 1)
            os.environ.setdefault(k.strip(), v.strip())


def items_from_args(a):
    from von_core.types import Item
    items = []
    if a.top:
        items.append(Item("top", a.top, photo_type=a.photo_type))
    if a.bottom:
        items.append(Item("bottom", a.bottom, length=a.bottom_length, photo_type=a.photo_type))
    if a.one_piece:
        items.append(Item("one_piece", a.one_piece, length=a.one_piece_length, photo_type=a.photo_type))
    if a.shoes:
        items.append(Item("shoes", a.shoes, photo_type=a.photo_type))
    if not items:
        sys.exit("give at least one of --top/--bottom/--one-piece/--shoes")
    return items


def add_item_args(ap):
    ap.add_argument("--person", required=True)
    ap.add_argument("--top")
    ap.add_argument("--bottom")
    ap.add_argument("--bottom-length", choices=["short", "long"])
    ap.add_argument("--one-piece")
    ap.add_argument("--one-piece-length", choices=["short", "long"])
    ap.add_argument("--shoes")
    ap.add_argument("--photo-type", default="auto", choices=["auto", "flat_lay", "model"])
    ap.add_argument("--pose", default=os.environ.get("VON_POSE_BACKEND", "rtmlib"),
                    help="rtmlib | rtmlib:performance | fixture:<path.json>")
