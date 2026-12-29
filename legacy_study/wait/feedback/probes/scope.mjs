// Stand-alone mechanism check. Purely local in-memory database, synthetic toy rows.
import { PGlite } from '@electric-sql/pglite'
import assert from 'node:assert/strict'
const db = new PGlite()
try {
    console.log((await db.query("SELECT version() AS engine")).rows[0].engine)
    await db.exec(`
      CREATE TEMP TABLE pencil (t integer);
      CREATE TEMP TABLE paint (t integer);
      CREATE TEMP TABLE card (c integer);
      INSERT INTO pencil VALUES (4), (5);
      INSERT INTO paint VALUES (5), (7);
      INSERT INTO card VALUES (23), (46);
    `)
    const q = "SELECT pencil.t, card.c FROM "
    const end = " ORDER BY 1, 2"
    const bad = q+"pencil, card JOIN paint ON pencil.t=paint.t"+end
    await assert.rejects(db.query(bad), err => err.code === '42P01')
    for (const join of [
        "pencil JOIN paint ON pencil.t=paint.t, card",
        "pencil CROSS JOIN card JOIN paint ON pencil.t=paint.t"
    ]) {
        const {rows} = await db.query(q+join+end)
        assert.deepEqual(rows,[{t:5,c:23},{t:5,c:46}])
    }
    console.log("PASS. Name out of scope (42P01), reordered and explicit joins give the same two expected rows.")
} finally { await db.close() }
