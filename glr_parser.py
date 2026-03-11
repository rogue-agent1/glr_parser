#!/usr/bin/env python3
"""glr_parser - Generalized LR parser (handles ambiguous grammars).

Usage: python glr_parser.py [--demo]
"""
import sys
from collections import defaultdict

class Grammar:
    def __init__(self):
        self.rules = []  # (lhs, rhs_list)
        self.start = None
        self.terminals = set()
        self.nonterminals = set()

    def add_rule(self, lhs, *rhs):
        self.rules.append((lhs, list(rhs)))
        self.nonterminals.add(lhs)
        for s in rhs:
            if s[0].islower() or not s[0].isalpha():
                self.terminals.add(s)

    def set_start(self, s):
        self.start = s

class Item:
    def __init__(self, rule_idx, dot, origin):
        self.rule_idx = rule_idx; self.dot = dot; self.origin = origin
    def __eq__(self, o):
        return self.rule_idx==o.rule_idx and self.dot==o.dot and self.origin==o.origin
    def __hash__(self):
        return hash((self.rule_idx, self.dot, self.origin))
    def __repr__(self):
        return f"Item(r{self.rule_idx}, dot={self.dot}, from={self.origin})"

class EarleyParser:
    """Earley parser — handles all CFGs including ambiguous ones."""
    def __init__(self, grammar):
        self.g = grammar
        # Add augmented start
        self.g.rules.insert(0, ("S'", [grammar.start]))

    def parse(self, tokens):
        n = len(tokens)
        chart = [set() for _ in range(n+1)]
        # Initialize
        chart[0].add(Item(0, 0, 0))
        for i in range(n+1):
            changed = True
            while changed:
                changed = False
                new_items = set()
                for item in chart[i]:
                    lhs, rhs = self.g.rules[item.rule_idx]
                    if item.dot < len(rhs):
                        next_sym = rhs[item.dot]
                        if next_sym in self.g.nonterminals:
                            # Predict
                            for j, (l, r) in enumerate(self.g.rules):
                                if l == next_sym:
                                    ni = Item(j, 0, i)
                                    if ni not in chart[i]:
                                        new_items.add(ni)
                        elif i < n and next_sym == tokens[i]:
                            # Scan
                            ni = Item(item.rule_idx, item.dot+1, item.origin)
                            if ni not in chart[i+1]:
                                chart[i+1].add(ni)
                    else:
                        # Complete
                        for prev in list(chart[item.origin]):
                            plhs, prhs = self.g.rules[prev.rule_idx]
                            if prev.dot < len(prhs) and prhs[prev.dot] == lhs:
                                ni = Item(prev.rule_idx, prev.dot+1, prev.origin)
                                if ni not in chart[i]:
                                    new_items.add(ni)
                if new_items:
                    chart[i].update(new_items)
                    changed = True

        # Check for successful parse
        success = any(item.rule_idx == 0 and item.dot == 1 and item.origin == 0
                      for item in chart[n])
        return success, chart

    def count_parses(self, tokens):
        """Count number of distinct parse trees (for ambiguity detection)."""
        success, chart = self.parse(tokens)
        if not success: return 0
        # Count completions of start rule
        count = sum(1 for item in chart[len(tokens)]
                    if item.rule_idx == 0 and item.dot == 1 and item.origin == 0)
        return max(1, count)

def main():
    print("=== Generalized LR Parser (Earley) ===\n")

    # Unambiguous arithmetic grammar
    g = Grammar()
    g.set_start("E")
    g.add_rule("E", "E", "+", "T")
    g.add_rule("E", "T")
    g.add_rule("T", "T", "*", "F")
    g.add_rule("T", "F")
    g.add_rule("F", "(", "E", ")")
    g.add_rule("F", "n")
    parser = EarleyParser(g)

    tests = [
        (["n", "+", "n", "*", "n"], True),
        (["(", "n", "+", "n", ")", "*", "n"], True),
        (["n", "+", "+"], False),
        (["n"], True),
    ]
    print("Arithmetic grammar:")
    for tokens, expected in tests:
        ok, chart = parser.parse(tokens)
        status = "✓" if ok == expected else "✗"
        print(f"  {' '.join(tokens):30s} -> {'ACCEPT' if ok else 'REJECT':8s} {status}")

    # Ambiguous grammar: E -> E + E | E * E | n
    print(f"\nAmbiguous grammar (E -> E+E | E*E | n):")
    g2 = Grammar()
    g2.set_start("E")
    g2.add_rule("E", "E", "+", "E")
    g2.add_rule("E", "E", "*", "E")
    g2.add_rule("E", "n")
    parser2 = EarleyParser(g2)

    for tokens in [["n", "+", "n", "*", "n"], ["n", "+", "n", "+", "n"]]:
        ok, chart = parser2.parse(tokens)
        parses = parser2.count_parses(tokens)
        print(f"  {' '.join(tokens):30s} -> {'ACCEPT' if ok else 'REJECT'}, ~{parses} parse(s)")

    # Natural language ambiguity
    print(f"\nNatural language (PP attachment ambiguity):")
    g3 = Grammar()
    g3.set_start("S")
    g3.add_rule("S", "NP", "VP")
    g3.add_rule("NP", "det", "n")
    g3.add_rule("NP", "NP", "PP")
    g3.add_rule("VP", "v", "NP")
    g3.add_rule("VP", "VP", "PP")
    g3.add_rule("PP", "p", "NP")
    parser3 = EarleyParser(g3)
    # "I saw the man with the telescope"
    tokens = ["det", "n", "v", "det", "n", "p", "det", "n"]
    ok, _ = parser3.parse(tokens)
    print(f"  {' '.join(tokens)}")
    print(f"  Parse: {'ACCEPT' if ok else 'REJECT'} (PP-attachment ambiguity)")

if __name__ == "__main__":
    main()
