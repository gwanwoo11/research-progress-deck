"""Report theme palettes and explicit or scheme color references in PPTX/POTX."""
import argparse
import sys

from deck_package import Deck


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("deck")
    parser.add_argument("--top", type=int, default=20)
    args = parser.parse_args()
    sys.stdout.reconfigure(encoding="utf-8")
    with Deck(args.deck) as deck:
        masters = deck.masters()
        slides = list(deck.slides())
        parts = [slide.part for slide in slides]
        for index, (_, master) in enumerate(masters, 1):
            theme = deck.related(master, "theme")
            print(f"Theme colors (master {index}: {master}; {theme or 'no theme'})")
            for slot, color in deck.theme_colors(theme).items():
                print(f"  {slot:9s} {color}")
            parts.append(master)
            parts.extend(layout for _, layout in deck.layouts(master))
        if not masters:
            print("No slide master listed")
        print("Most used color references (slides, layouts, masters)")
        for color, count in deck.colors_used(parts).most_common(args.top):
            print(f"  {color:16s} {count}")
        print("scheme:* entries refer to theme slots; color overrides and transforms can affect display.")


if __name__ == "__main__":
    main()
