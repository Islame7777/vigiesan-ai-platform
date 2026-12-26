"""Checks that every pending composer element reaches the same question."""
from multimodal import compose_question


def main() -> int:
    combined = compose_question("Vérifie cette alarme", "Le voyant clignote", True)
    assert "Vérifie cette alarme" in combined
    assert "Le voyant clignote" in combined
    assert compose_question("", "Texte reconnu") == "Texte reconnu"
    assert compose_question("", "", True).startswith("Analyse la photo")
    assert compose_question("", "", False) == ""
    print("4/4 multimodal composition checks passed")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
