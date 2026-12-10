#!/usr/bin/env python3
"""
Zero-trust standalone verifier for the 275-op (249S + 26M) Curve25519 scalar
inversion addition chain (exponent L - 2).

Verifies:
  1. Every step starts strictly from {1} (no hidden precomputations).
  2. Exact operation counts: 249 squarings + 26 multiplications = 275 total ops.
  3. Exact final exponent == L - 2.
  4. Exact peak live 256-bit register count (liveness analysis).
  5. 100 random 256-bit modular-inverse checks: execute chain mod L, assert inv(x)*x == 1 mod L.
"""
import random
import re
import sys
from pathlib import Path

L_CURVE25519 = 0x1000000000000000000000000000000014DEF9DEA2F79CD65812631A5CF5D3ED
E_CURVE25519 = L_CURVE25519 - 2


def parse_acc(path: Path):
    cur_var = {"x": "x"}
    ssa_ops = []
    ssa_val = {"x": 1}
    n_sq = 0
    n_mul = 0
    step_id = 0
    last_dst = "x"

    for raw_line in path.read_text().splitlines():
        line = raw_line.split("//", 1)[0].split("#", 1)[0].strip()
        if not line:
            continue

        m = re.match(r"(\w+)\s*=\s*double\((\w+)\)", line)
        if m:
            dst, src = m.group(1), m.group(2)
            s_src = cur_var[src]
            step_id += 1
            s_dst = f"r{step_id}"
            ssa_ops.append((s_dst, s_src, s_src))
            ssa_val[s_dst] = ssa_val[s_src] * 2
            cur_var[dst] = s_dst
            last_dst = s_dst
            n_sq += 1
            continue

        m = re.match(r"(\w+)\s*=\s*shift\((\w+),\s*(\d+)\)", line)
        if m:
            dst, src, k = m.group(1), m.group(2), int(m.group(3))
            s_cur = cur_var[src]
            for _ in range(k):
                step_id += 1
                s_dst = f"r{step_id}"
                ssa_ops.append((s_dst, s_cur, s_cur))
                ssa_val[s_dst] = ssa_val[s_cur] * 2
                s_cur = s_dst
                n_sq += 1
            cur_var[dst] = s_cur
            last_dst = s_cur
            continue

        m = re.match(r"(?:(\w+)\s*=\s*|return\s+)add\(shift\((\w+),\s*(\d+)\),\s*(\w+)\)", line)
        if m:
            dst = m.group(1) or "__ret__"
            src, k, b = m.group(2), int(m.group(3)), m.group(4)
            s_cur = cur_var[src]
            for _ in range(k):
                step_id += 1
                s_dst = f"r{step_id}"
                ssa_ops.append((s_dst, s_cur, s_cur))
                ssa_val[s_dst] = ssa_val[s_cur] * 2
                s_cur = s_dst
                n_sq += 1
            sb = cur_var[b]
            step_id += 1
            s_dst = f"r{step_id}"
            ssa_ops.append((s_dst, s_cur, sb))
            ssa_val[s_dst] = ssa_val[s_cur] + ssa_val[sb]
            cur_var[dst] = s_dst
            last_dst = s_dst
            if s_cur == sb:
                n_sq += 1
            else:
                n_mul += 1
            continue

        m = re.match(r"(?:(\w+)\s*=\s*|return\s+)add\((\w+),\s*(\w+)\)", line)
        if m:
            dst = m.group(1) or "__ret__"
            a, b = m.group(2), m.group(3)
            sa, sb = cur_var[a], cur_var[b]
            step_id += 1
            s_dst = f"r{step_id}"
            ssa_ops.append((s_dst, sa, sb))
            ssa_val[s_dst] = ssa_val[sa] + ssa_val[sb]
            cur_var[dst] = s_dst
            last_dst = s_dst
            if sa == sb:
                n_sq += 1
            else:
                n_mul += 1
            continue

        raise ValueError(f"Unrecognized instruction: {line}")

    return ssa_ops, ssa_val, last_dst, n_sq, n_mul


def peak_live_regs(ops, final_var, input_var="x"):
    last_use = {final_var: len(ops)}
    for i, (dst, a, b) in enumerate(ops):
        last_use[a] = i
        last_use[b] = i
    live = {input_var}
    peak_inplace = len(live)
    peak_ssa = len(live)
    for i, (dst, a, b) in enumerate(ops):
        peak_ssa = max(peak_ssa, len(live | {dst}))
        live.add(dst)
        if last_use.get(a, -1) == i and a != dst:
            live.discard(a)
        if last_use.get(b, -1) == i and b != dst:
            live.discard(b)
        peak_inplace = max(peak_inplace, len(live))
    return peak_inplace, peak_ssa


def main():
    acc_path = Path(__file__).parent / "curve25519_inv_249s_26m.acc"
    ops, vals, final_var, n_sq, n_mul = parse_acc(acc_path)

    assert vals[final_var] == E_CURVE25519, (
        f"Exponent mismatch!\n  got: {hex(vals[final_var])}\n  exp: {hex(E_CURVE25519)}"
    )
    assert n_sq == 249 and n_mul == 26 and (n_sq + n_mul) == 275, (
        f"Unexpected op count: {n_sq}S + {n_mul}M = {n_sq + n_mul}"
    )

    p_in, p_ssa = peak_live_regs(ops, final_var)

    # Execute full chain mod L on 100 random 256-bit scalars
    rng = random.Random(0x25519)
    test_inputs = [2, 3, 5, L_CURVE25519 - 1] + [rng.randrange(2, L_CURVE25519 - 1) for _ in range(96)]
    for x in test_inputs:
        env = {"x": x}
        for dst, a, b in ops:
            env[dst] = (env[a] * env[b]) % L_CURVE25519
        inv_x = env[final_var]
        assert (inv_x * x) % L_CURVE25519 == 1, f"Inverse check failed for x={hex(x)}"

    print(f"[PASS] Verified {acc_path.name}")
    print(f"  Target exponent : L - 2 = {hex(E_CURVE25519)}")
    print(f"  Operations      : {n_sq + n_mul} total = {n_sq} S + {n_mul} M")
    print(f"  Weighted costs  : 0.75S+M={0.75*n_sq+n_mul:.2f} | 0.80S+M={0.80*n_sq+n_mul:.2f} | "
          f"0.85S+M={0.85*n_sq+n_mul:.2f} | 0.92S+M={0.92*n_sq+n_mul:.2f}")
    print(f"  Peak live regs  : {p_in} (in-place, {p_in*32} B) / {p_ssa} (SSA, {p_ssa*32} B)")
    print(f"  Modular checks  : 100/100 exact (inv(x) * x == 1 mod L)")

    # Also verify chain_steps.txt if present
    steps_path = Path(__file__).parent / "chain_steps.txt"
    if steps_path.exists():
        chain = [1]
        s_sq = s_mul = 0
        for raw_line in steps_path.read_text().splitlines():
            line = raw_line.split("#", 1)[0].strip()
            if not line:
                continue
            parts = line.split()
            idx, i, j = int(parts[0]), int(parts[1]), int(parts[2])
            assert idx == len(chain), f"Index mismatch at {idx}"
            assert 0 <= i < len(chain) and 0 <= j < len(chain)
            chain.append(chain[i] + chain[j])
            if i == j:
                s_sq += 1
            else:
                s_mul += 1
        assert chain[-1] == E_CURVE25519, "chain_steps.txt final value mismatch!"
        assert s_sq == 249 and s_mul == 26, f"chain_steps.txt op mismatch: {s_sq}S+{s_mul}M"
        print(f"[PASS] Verified {steps_path.name}: {len(chain)-1} steps ({s_sq} S + {s_mul} M) == L - 2")


if __name__ == "__main__":
    main()
