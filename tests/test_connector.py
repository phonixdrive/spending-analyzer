"""Uses the connector like an AI app would, through the official MCP client. Needs: pip install mcp, and node. Skipped if one is missing."""

import asyncio
import re
import shutil
from pathlib import Path

import pytest

mcp = pytest.importorskip("mcp")
if not shutil.which("node"):
    pytest.skip("node is missing", allow_module_level=True)
ROOT = Path(__file__).parent.parent


def test_whole_way_with_own_files(tmp_path):
    from mcp import ClientSession, StdioServerParameters
    from mcp.client.stdio import stdio_client

    async def go():
        server = StdioServerParameters(command="node", args=[str(ROOT / "connector/server/index.js")],
                                       env={"SPENDING_ANALYZER_FOLDER": str(tmp_path), "SPENDING_ANALYZER_HIDE": "Maria", "PATH": str(Path(shutil.which("node")).parent)})
        async with stdio_client(server) as (r, w), ClientSession(r, w) as s:
            await s.initialize()
            tools = {t.name for t in (await s.list_tools()).tools}
            assert {"add_bank_file", "overview", "save_answers"} <= tools

            async def call(name, **args):
                out = await s.call_tool(name, args)
                return out.content[0].text, bool(getattr(out, "isError", False) or getattr(out, "is_error", False))

            text, error = await call("overview")
            assert error and "no bank files yet" in text
            text, _ = await call("open_example")
            assert "EXAMPLE STUDENT" in text and "Left to spend until November 30: $318.25" in text
            await call("close_example")
            assert (await call("overview"))[1] and not list(tmp_path.iterdir())          # the example is never saved

            text, _ = await call("add_bank_file", path=str(ROOT / "data/example/card.csv"), account="Credit card")
            assert "Read 113 charges, 113 of them are new" in text
            text, _ = await call("add_bank_file", path=str(ROOT / "data/example/card.csv"), account="Credit card")
            assert "0 of them are new" in text
            await call("add_bank_file", path=str(ROOT / "data/example/checking.csv"), account="Checking")
            prompt, _ = await call("stores_to_sort")
            lines = re.findall(r"^(\d+) \| (.+) \| -?[\d,.]+$", prompt, re.M)
            assert len(lines) > 100
            rows = "\n".join(f"{n} | {'Rent & Utilities' if 'RENT' in t else 'Income' if 'PAYROLL' in t else 'Transfers' if 'TRANSFER' in t or 'PYMT' in t else 'Groceries'} | "
                             f"{'unsure' if 'AMAZON' in t else 'sure'}" for n, t in lines)
            text, _ = await call("save_sorting", rows=rows)
            assert f"Read {len(lines)} of {len(lines)} rows" in text
            text, _ = await call("questions", most=2)
            ids = re.findall(r"^([0-9a-f]{10}): ", text, re.M)
            assert len(ids) == 2
            before = int(re.match(r"(\d+) questions", text)[1])
            text, _ = await call("save_answers", answers=[{"id": i, "category": "Shopping"} for i in ids])
            assert "Saved 2." in text and int(re.search(r"(\d+) questions are left", text)[1]) <= before - 2
            assert (await call("save_answers", answers=[{"id": "x", "category": "Shopping"}]))[1]
            assert (await call("save_answers", answers=[{"id": ids[0], "category": "Cars"}]))[1]
            text, _ = await call("change_settings", balance=900, goal_name="Trip", goal_amount=300, goal_date="2027-03-12", budget={"Dining": 60})
            assert "Goal: Trip, $300.00 by March 12, 2027" in text and "- Dining: " in text and ", $60.00, " in text
            text, _ = await call("bills")
            assert re.search(r"2026-12-01 Rent \$650\.00 a month", text) and "Lowest point" in text
            assert "with this id" in (await call("change_settings", not_a_bill="nothing"))[0]
            assert "$5.00" in (await call("can_i_afford", price=5))[0]
            assert "2026-07: pay" in (await call("months"))[0]
            assert (await call("add_bank_file", path="/etc/hosts", account="x"))[1]
            assert [p.name for p in tmp_path.iterdir()] == ["spending-analyzer-data.json"]

    asyncio.run(go())
