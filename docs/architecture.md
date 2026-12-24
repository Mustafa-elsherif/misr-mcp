# Architecture

```
Natural Earth + HRSL ──► scripts/governorates.py ──► src/misr/data/governorates.json   (27 points, people)
NASA POWER hourly    ──► power.fetch ──► data/power/ISO_YEAR.json  (135 answers, digests kept)
                                         │
                         build.py: sun.position ▸ pv.plane_of_array ▸ pv.iam ▸ pv.cell_temperature ▸ pv.ac_power
                                         │
                                         ▼
                             src/misr/data/solar.json  (the bundle)
                                         │
             tools.py (five read-only answers) ◄── mcp.py (JSON-RPC over stdio) ◄── an agent
                                         ▲
                                       cli.py
```

**Precompute, then answer.** The server never fetches anything. Everything it says comes from a bundle built ahead of time and kept in git, with the SHA-256 of every POWER answer it was built from. An agent's question can't make it reach the network, read a file or run anything, and the same question always gets the same answer.

**Checked inputs.** Every tool's arguments are checked against its schema before it runs: types, required keys, no unknown keys, enumerations, string lengths, list lengths and number bounds, with NaN and booleans refused. A message longer than 64 kB is refused unread. A mistake comes back as a tool result with `isError`, which the agent can read and correct, never as a crash.

**Names people type.** A governorate can be asked for in Arabic or English, with or without "محافظة", with any alef or ta marbuta, by its ISO code, its capital or a common spelling (Assiut, Asyut). A near miss of one letter is accepted; anything further gets three suggestions instead of a guess.

**Answers carry their limits.** Every estimate includes its range over five years, the data it came from and what it leaves out, so an agent repeating a figure has the caveat with it.
