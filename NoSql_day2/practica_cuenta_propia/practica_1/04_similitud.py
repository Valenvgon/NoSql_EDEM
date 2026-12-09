"""Paso 4: comparar frases o chunks mediante similitud, distancia y ángulo."""
import argparse
from lab_utils import TEXT, chunks, connect, cosine_details, embedding

parser = argparse.ArgumentParser(description=__doc__)
parser.add_argument("--chunks", action="store_true", help="Compara los chunks del texto de ejemplo")
parser.add_argument("--texto", default=TEXT, help="Texto que se divide con --chunks")
args = parser.parse_args()

texts = ([part[2] for part in chunks(args.texto)] if args.chunks else [
    "Un gato duerme en el sofá.",
    "Un felino descansa sobre el sofá.",
    "Una nave espacial viaja a Marte.",
])
if len(texts) < 2:
    parser.error("Se necesitan al menos dos chunks para comparar.")
session, project, location = connect()
print(f"Se enviarán {len(texts)} peticiones a Vertex AI.\n")
vectors = []
for index, text in enumerate(texts, 1):
    vector, _ = embedding(session, project, location, text, "SEMANTIC_SIMILARITY")
    vectors.append(vector)
    print(f"{index}. {text}")

for i in range(len(texts)):
    for j in range(i + 1, len(texts)):
        dot, norm_a, norm_b, cosine, angle = cosine_details(vectors[i], vectors[j])
        print(f"\nComparación {i + 1} ↔ {j + 1}")
        print(f"  Producto escalar: {dot:.6f}")
        print(f"  Normas: {norm_a:.6f} y {norm_b:.6f}")
        print(f"  Similitud coseno = producto / (norma A × norma B): {cosine:.6f}")
        print(f"  Distancia coseno = 1 - similitud: {1 - cosine:.6f}")
        print(f"  Ángulo = arccos(similitud): {angle:.2f}°")
print("\nMayor similitud y menor ángulo indican vectores más próximos en dirección.")
