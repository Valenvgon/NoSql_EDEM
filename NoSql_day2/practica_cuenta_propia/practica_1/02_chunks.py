"""Paso 2: crear fragmentos a partir de unidades visuales, con solapamiento."""
import argparse
from lab_utils import TEXT, chunks

parser = argparse.ArgumentParser(description=__doc__)
parser.add_argument("--texto", default=TEXT)
parser.add_argument("--tamano", type=int, default=8, help="Unidades visuales por chunk")
parser.add_argument("--solapamiento", type=int, default=2, help="Unidades repetidas")
args = parser.parse_args()

try:
    result = chunks(args.texto, args.tamano, args.solapamiento)
except ValueError as exc:
    parser.error(str(exc))

print("Texto original:", args.texto)
print(f"\nTamaño: {args.tamano}; solapamiento: {args.solapamiento} unidades visuales")
print("Los límites son didácticos: no representan los tokens del modelo.\n")
for index, (start, end, chunk) in enumerate(result, 1):
    print(f"Chunk {index} | unidades {start + 1}–{end}: {chunk!r}")
if not result:
    print("El texto no contiene unidades visuales.")
