"""Paso 1: separación visual de texto; no muestra los tokens reales de Gemini."""
import argparse
from lab_utils import TEXT, visual_tokens

parser = argparse.ArgumentParser(description=__doc__)
parser.add_argument("--texto", default=TEXT)
args = parser.parse_args()

print("Texto original:", args.texto)
print("\nUnidades visuales (palabras y signos; NO tokens reales de Gemini):")
for index, token in enumerate(visual_tokens(args.texto), 1):
    print(f"{index:2}. {token.group()!r}  caracteres [{token.start()}:{token.end()}]")
print("\nGemini puede dividir palabras, espacios y signos de otra manera.")
