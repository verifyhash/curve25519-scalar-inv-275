# Curve25519 Scalar Inversion (`L - 2`) — 275-Op Addition Chain (`249 S + 26 M`)

[![DOI](https://zenodo.org/badge/DOI/10.5281/zenodo.25033597.svg)](https://doi.org/10.5281/zenodo.25033597)

Author: **VerifyHash** (<https://verifyhash.com>)  
Date: 2026

A constant-time Fermat addition chain for **Curve25519 / Ed25519 / Ristretto255 scalar inversion** ($x^{-1} \equiv x^{L-2} \pmod L$):

```text
L     = 0x1000000000000000000000000000000014DEF9DEA2F79CD65812631A5CF5D3ED
L - 2 = 0x1000000000000000000000000000000014DEF9DEA2F79CD65812631A5CF5D3EB
```

## Summary

- **Total operations:** **`275`** (`249` squarings + `26` multiplications)
- **Strict Pareto dominance over `243S + 32M = 275`:** Ties the shortest known 275-op chain length while replacing **6 multiplications with 6 squarings**, yielding a strictly lower cost for **every `S/M < 1.00`**.
- **Listed:** since 10 December 2026 this chain is the one listed for Curve25519 scalar inversion at [`additionchains.com`](https://additionchains.com/LargeChains.html).
- **Peak live registers:** **`11`** 256-bit registers in-place (`352 bytes` stack; `12` in pure SSA = `384 bytes`), with zero long-lived peeled powers.
- **Key structure:** Uses a non-binary power-of-2 bridge (`512 = 33 + 479`) that skips `64, 128, 256` completely, constructing `2^127` together with all 9 precomputed tail values in `124 S + 10 M`, followed by a `125 S + 16 M` tail.

## Cost Comparison Across All `S/M` Ratios

| S/M Ratio | Profile | Binary (`252S+72M`) | `addchain` v0.4.0 (`249S+34M`) | Previous Best (`243S+32M`) | **This Chain (`249S+26M`)** | Margin vs `243S+32M` |
|---:|---|---:|---:|---:|---:|---:|
| **0.70** | Fast squaring | 248.40 | 208.30 | 202.10 | **200.30** | **-1.80 M** |
| **0.75** | Lower bound | 261.00 | 220.75 | 214.25 | **212.75** | **-1.50 M** |
| **0.77** | 4-limb 64-bit Sparse-`L` | 266.04 | 225.73 | 219.11 | **217.73** | **-1.38 M** |
| **0.80** | Standard (`0.8S + M`) | 273.60 | 233.20 | 226.40 | **225.20** | **-1.20 M** |
| **0.85** | Modern x86 | 286.20 | 245.65 | 238.55 | **237.65** | **-0.90 M** |
| **0.92** | Heavy 5-limb Montgomery | 303.84 | 263.08 | 255.56 | **255.08** | **-0.48 M** |
| **1.00** | Unweighted length (`S + M`) | 324 | 283 | 275 | **275** | **Tie (-6 M)** |

## Files

- `curve25519_inv_249s_26m.acc` — Human-readable `addchain`-style schedule (`double`, `shift`, `add`).
- `chain_steps.txt` — Explicit 275-step index representation (`a[k] = a[i] + a[j]`, `a[0] = 1`).
- `verify.py` — Zero-dependency Python verifier checking both files from `{1}`, exact op counts, peak live registers, and 100 random 256-bit modular inverses (`inv(x) * x == 1 mod L`).

## Quick Verification

```bash
python3 verify.py
```

Expected output:

```text
[PASS] Verified curve25519_inv_249s_26m.acc
  Target exponent : L - 2 = 0x1000000000000000000000000000000014def9dea2f79cd65812631a5cf5d3eb
  Operations      : 275 total = 249 S + 26 M
  Weighted costs  : 0.75S+M=212.75 | 0.80S+M=225.20 | 0.85S+M=237.65 | 0.92S+M=255.08
  Peak live regs  : 11 (in-place, 352 B) / 12 (SSA, 384 B)
  Modular checks  : 100/100 exact (inv(x) * x == 1 mod L)
[PASS] Verified chain_steps.txt: 275 steps (249 S + 26 M) == L - 2
```

## License

MIT License — free for use in cryptographic libraries with attribution.

## Cite

VerifyHash (2026). *Curve25519 scalar inversion (L - 2): 275-operation addition chain, 249 S + 26 M.* Zenodo. <https://doi.org/10.5281/zenodo.25033597>
