from __future__ import annotations

import re


class TextNormalizer:
    """
    Normalizes any text — math, LaTeX, Greek letters, symbols, markdown —
    into plain spoken English suitable for Pocket TTS.
    """

    # LaTeX commands → spoken words (order matters: longer patterns first)
    _LATEX_COMMANDS: list[tuple[str, str]] = [
        (r"\\lim_{([^}]*)}", r"the limit as \1"),
        (r"\\lim", "the limit"),
        (r"\\frac{([^}]*)}{([^}]*)}", r"\1 over \2"),
        (r"\\sqrt{([^}]*)}", r"the square root of \1"),
        (r"\\sqrt", "square root"),
        (r"\\cdot", " times "),
        (r"\\times", " times "),
        (r"\\div", " divided by "),
        (r"\\pm", " plus or minus "),
        (r"\\mp", " minus or plus "),
        (r"\\leq", " less than or equal to "),
        (r"\\geq", " greater than or equal to "),
        (r"\\neq", " not equal to "),
        (r"\\approx", " approximately equal to "),
        (r"\\infty", " infinity "),
        (r"\\sum_{([^}]*)}\^{([^}]*)}", r"the sum from \1 to \2 of"),
        (r"\\sum", " the sum of "),
        (r"\\int_{([^}]*)}\^{([^}]*)}", r"the integral from \1 to \2 of"),
        (r"\\int", " the integral of "),
        (r"\\partial", " partial "),
        (r"\\nabla", " del "),
        (r"\\to", " approaches "),
        (r"\\rightarrow", " approaches "),
        (r"\\leftarrow", " from "),
        (r"\\Rightarrow", " implies "),
        (r"\\Leftrightarrow", " if and only if "),
        (r"\\forall", " for all "),
        (r"\\exists", " there exists "),
        (r"\\in", " in "),
        (r"\\notin", " not in "),
        (r"\\subset", " is a subset of "),
        (r"\\cup", " union "),
        (r"\\cap", " intersection "),
        (r"\\emptyset", " empty set "),
        (r"\\mathbb{R}", " the real numbers "),
        (r"\\mathbb{C}", " the complex numbers "),
        (r"\\mathbb{Z}", " the integers "),
        (r"\\mathbb{N}", " the natural numbers "),
        (r"\\text{([^}]*)}", r"\1"),
        (r"\\mathrm{([^}]*)}", r"\1"),
        (r"\\mathbf{([^}]*)}", r"\1"),
        (r"\\left\(", " "),
        (r"\\right\)", " "),
        (r"\\left\[", " "),
        (r"\\right\]", " "),
        (r"\\left\|", " absolute value of "),
        (r"\\right\|", " "),
        (r"\\[a-zA-Z]+", ""),  # strip remaining unknown LaTeX commands
    ]

    # Greek letters → spoken names
    _GREEK: list[tuple[str, str]] = [
        ("α", "alpha"), ("β", "beta"), ("γ", "gamma"), ("δ", "delta"),
        ("ε", "epsilon"), ("ζ", "zeta"), ("η", "eta"), ("θ", "theta"),
        ("ι", "iota"), ("κ", "kappa"), ("λ", "lambda"), ("μ", "mu"),
        ("ν", "nu"), ("ξ", "xi"), ("π", "pi"), ("ρ", "rho"),
        ("σ", "sigma"), ("τ", "tau"), ("υ", "upsilon"), ("φ", "phi"),
        ("χ", "chi"), ("ψ", "psi"), ("ω", "omega"),
        ("Α", "Alpha"), ("Β", "Beta"), ("Γ", "Gamma"), ("Δ", "Delta"),
        ("Ε", "Epsilon"), ("Ζ", "Zeta"), ("Η", "Eta"), ("Θ", "Theta"),
        ("Λ", "Lambda"), ("Μ", "Mu"), ("Ξ", "Xi"), ("Π", "Pi"),
        ("Σ", "Sigma"), ("Τ", "Tau"), ("Φ", "Phi"), ("Χ", "Chi"),
        ("Ψ", "Psi"), ("Ω", "Omega"),
    ]

    # Math/special symbols → spoken words
    _SYMBOLS: list[tuple[str, str]] = [
        ("≤", " less than or equal to "),
        ("≥", " greater than or equal to "),
        ("≠", " not equal to "),
        ("≈", " approximately equal to "),
        ("∞", " infinity "),
        ("∑", " the sum of "),
        ("∏", " the product of "),
        ("∫", " the integral of "),
        ("∂", " partial "),
        ("∇", " del "),
        ("√", " square root of "),
        ("∈", " in "),
        ("∉", " not in "),
        ("⊂", " is a subset of "),
        ("∪", " union "),
        ("∩", " intersection "),
        ("∅", " empty set "),
        ("→", " approaches "),
        ("⇒", " implies "),
        ("⟺", " if and only if "),
        ("∀", " for all "),
        ("∃", " there exists "),
        ("±", " plus or minus "),
        ("∓", " minus or plus "),
        ("×", " times "),
        ("÷", " divided by "),
        ("·", " times "),
        ("°", " degrees "),
        ("²", " raise to 2 "),
        ("³", " raise to 3 "),
        ("¹", ""),
        ("⁰", " to the power of zero "),
        ("½", " one half "),
        ("¼", " one quarter "),
        ("¾", " three quarters "),
        ("|", " absolute value "),
        ("‖", " norm of "),
    ]

    def normalize(self, text: str) -> str:
        if not text:
            return text

        result = text

        # 1. Strip LaTeX math delimiters $$ ... $$ and $ ... $
        result = re.sub(r"\$\$(.+?)\$\$", r" \1 ", result, flags=re.S)
        result = re.sub(r"\$(.+?)\$", r" \1 ", result)

        # 2. Apply LaTeX command substitutions
        for pattern, replacement in self._LATEX_COMMANDS:
            result = re.sub(pattern, replacement, result)

        # 3. Function notation: u(x,t) → u of x comma t,  X(x) → X of x
        def _fn_notation(m: re.Match) -> str:
            name = m.group(1)
            args = re.sub(r"\s*,\s*", " comma ", m.group(2).strip())
            return f"{name} of {args}"
        result = re.sub(r"([A-Za-z][A-Za-z0-9]*)\(([^()]+)\)", _fn_notation, result)

        # 5. Handle superscripts: x^{2} → x raise to 2
        result = re.sub(r"\^\{([^}]+)\}", r" raise to \1", result)
        result = re.sub(r"\^([a-zA-Z0-9]+)", r" raise to \1", result)

        # 6. Handle subscripts: x_{n} → x sub n
        result = re.sub(r"_\{([^}]+)\}", r" sub \1", result)
        result = re.sub(r"_([a-zA-Z0-9])", r" sub \1", result)

        # 7. Greek letters
        for symbol, word in self._GREEK:
            result = result.replace(symbol, f" {word} ")

        # 8. Math/special symbols
        for symbol, word in self._SYMBOLS:
            result = result.replace(symbol, word)

        # 9. Markdown cleanup
        result = re.sub(r"```.*?```", " ", result, flags=re.S)
        result = re.sub(r"`([^`]*)`", r"\1", result)
        result = re.sub(r"^#{1,6}\s+", "", result, flags=re.M)
        result = re.sub(r"^\s*[-*•]\s+", "", result, flags=re.M)
        result = re.sub(r"\[(.*?)\]\(.*?\)", r"\1", result)
        result = re.sub(r"[*_~]", "", result)

        # 10. Equals sign
        result = re.sub(r"\s*=\s*", " equals ", result)

        # 11. Double negative
        result = re.sub(r"(?<![a-zA-Z0-9])--([a-zA-Z0-9])", r"negative negative \1", result)

        # 12. Single negative before digit or variable: -4 → negative 4, -M → negative M
        result = re.sub(r"(?<![a-zA-Z0-9])-([a-zA-Z0-9])", r"negative \1", result)

        # 13. Strip residual non-ASCII non-math characters (fallback for non-English LLM output)
        result = re.sub(r"[^\x00-\x7F]+", " ", result)

        # 14. Collapse whitespace
        result = re.sub(r"\s+", " ", result)

        return result.strip()


# Keep SpeechCleaner as an alias so existing imports don't break
SpeechCleaner = TextNormalizer
