import assert from "node:assert/strict"
import { readFileSync } from "node:fs"
import { test } from "node:test"
import { parseSnapshot } from "../src/snapshot.ts"

const load = (name: string) =>
  readFileSync(new URL("../data/research/" + name, import.meta.url), "utf8")

const inputs = () => ({
  benchmark: load("benchmark.csv"),
  universe: load("universe.csv"),
})

test("loads the workshop universe and preserves unmatched benchmark rows", () => {
  const snapshot = parseSnapshot(inputs())
  assert.equal(snapshot.universe.length, 209)
  assert.equal(snapshot.benchmark.length, 211)
  assert.equal(snapshot.benchmark.filter((row) => row.issuer_id === "").length, 2)
})

const universe = "issuer_id,name\nEU001,Émetteur test\n"
const benchmark = "issuer_id,reference_key,weight_pct,match_status\nEU001,ref-1,4.5,resolved\n"

test("rejects benchmark issuers absent from the universe", () => {
  assert.throws(() => parseSnapshot({ universe, benchmark: benchmark.replace("EU001", "UNKNOWN") }), /UNKNOWN/)
})

test("rejects missing benchmark weights", () => {
  assert.throws(() => parseSnapshot({ universe, benchmark: benchmark.replace("4.5", "") }), /[Pp]oids/)
})

test("rejects duplicate issuer keys", () => {
  assert.throws(() => parseSnapshot({ universe: universe + "EU001,Doublon\n", benchmark }), /EU001/)
})
