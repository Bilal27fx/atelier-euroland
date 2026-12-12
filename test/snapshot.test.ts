import assert from "node:assert/strict"
import { readFileSync } from "node:fs"
import { test } from "node:test"
import { parseSnapshot } from "../src/snapshot.ts"

const load = (name: string) =>
  readFileSync(new URL("../public/data/demo/" + name, import.meta.url), "utf8")

const inputs = () => ({
  fund: load("fund.csv"),
  benchmark: load("benchmark.csv"),
  universe: load("universe.csv"),
})

test("loads a dated fund, benchmark and research universe", () => {
  const snapshot = parseSnapshot(inputs())
  assert.equal(snapshot.asOf, "2026-12-11")
  assert.equal(snapshot.fund.length, 4)
  assert.equal(snapshot.benchmark.length, 6)
  assert.equal(snapshot.universe.length, 8)
  assert.ok(snapshot.universe.some((issuer) => issuer.credit_spread_bps === ""))
  assert.ok(snapshot.universe.some((issuer) => issuer.latest_event.includes(",")))
})

test("rejects holdings absent from the issuer universe", () => {
  const files = inputs()
  files.fund = files.fund.replace("EU001", "UNKNOWN")
  assert.throws(() => parseSnapshot(files), /UNKNOWN/)
})

test("rejects inconsistent snapshot dates", () => {
  const files = inputs()
  files.benchmark = files.benchmark.replace("2026-12-11", "2026-12-10")
  assert.throws(() => parseSnapshot(files), /date/)
})

test("rejects duplicate issuer keys", () => {
  const files = inputs()
  files.fund += files.fund.trim().split("\n")[1] + "\n"
  assert.throws(() => parseSnapshot(files), /EU001/)
})
