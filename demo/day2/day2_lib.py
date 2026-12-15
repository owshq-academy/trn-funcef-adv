"""Helpers for the Day 2 notebooks.

Block 2.1 continues Monday's case with the same analyst (Ana), the same scripted 15-turn session and the same probe,
so those helpers are reused from day1/day1_lib.py. The recorded sessions it loads were saved by day1/00_prep.
"""
import os
import sys

_HERE = os.path.dirname(os.path.abspath(__file__))
_DAY1 = os.path.join(os.path.dirname(_HERE), "day1")
if _DAY1 not in sys.path:
    sys.path.insert(0, _DAY1)

from day1_lib import *  # noqa: F401,F403,E402  (ANA, ANA_INTRO, ANA_QUESTION, LONG_SESSION, PROBE, probe, tally, pick, ...)


# ---------------------------------------------------------------- Tuesday's team as one object (block 2.4, the close)
#
# 05_two_colleagues builds the numbers agent, the regulation agent and the orchestrator cell by cell. Team packs the
# same three agents, with the same prompts and descriptions, so the benchmark can call them like one agent:
#
#     team = Team("ana@example.com", memory=store)
#     res = team.ask("...")          # res.input_tokens is the whole team's bill, not only the orchestrator's

from agent import config, context, tools as T          # noqa: E402
from agent.agent import RetentionAgent                 # noqa: E402
from agent.runtime import format_rows, sql             # noqa: E402

RULE = config.PRIVACY_RULE
REG_INSTRUCTIONS = ("You answer questions about the plan regulation for the retention team. Read the sections you need with "
                    "ler_regulamento and cite them by id, for example art-06. Answer in English, briefly.")
ORCH_SYSTEM = ("You coordinate two colleagues for the retention team of a pension fund. Split the request, ask each colleague "
               "the part it knows, then answer in English, briefly, and keep the regulation section ids your colleague cites. "
               "A colleague does not see this conversation: put every fact it needs into the question you send. "
               + RULE)
NUMBERS_DESC = "Ask the numbers agent: counts, rates, balances as ranges, and the profile of one participant."
REGULATION_DESC = "Ask the regulation agent: rules, deadlines and percentages of the plan, cited by section id."
ONE_QUESTION = {"type": "object", "properties": {"question": {"type": "string"}}, "required": ["question"]}


def make(name, system, tools):
    """An agent with its own name, its own prompt and its own tools. The loop is Monday's, unchanged."""
    a = RetentionAgent("v1")
    a.name, a.tools = name, tools
    a.system = system if isinstance(system, str) else "\n\n".join(system)
    a.tool_specs = [t.spec() for t in tools]
    return a


def governed_profile():
    """The Unity Catalog function from block 2.2 (03_governed_tool), as a tool. The policy lives in the function."""
    def perfil_participante(id_participante: int) -> str:
        cols, rows = sql(f"SELECT * FROM {config.TARGET}.perfil_participante(:id)", {"id": int(id_participante)})
        return format_rows(cols, rows) if rows else "No participant with this id."

    return T.Tool("perfil_participante",
                  "Profile of one participant: plan, age, tenure, balance range, exit reason, option, deadline, last contact note.",
                  {"type": "object", "properties": {"id_participante": {"type": "integer"}}, "required": ["id_participante"]},
                  perfil_participante)


class Team:
    """An orchestrator, a numbers agent and a regulation agent. With a memory store, the orchestrator also remembers the analyst."""

    name = "retention_team_v2"

    def __init__(self, actor_id: str, memory=None):
        parts = dict(context.system_parts("v1", pinned_rules=[RULE]))
        self.asked = []          # the colleague runs of the last question
        self.numbers = make("numbers_agent",
                            [parts["instructions"], parts["table index"], parts["pinned rules"]],
                            [T.sql_tool(capped=True), governed_profile()])
        self.regulation = make("regulation_agent",
                               [REG_INSTRUCTIONS, parts["regulation table of contents"], parts["pinned rules"]],
                               [T.regulation_tool()])
        system, tools = [ORCH_SYSTEM], [self._colleague("ask_numbers", NUMBERS_DESC, self.numbers),
                                        self._colleague("ask_regulation", REGULATION_DESC, self.regulation)]
        if memory is not None:   # memory belongs to the agent that talks to the analyst, bound to the analyst in code
            system.append(context.MEMORY_V1)
            tools += T.memory_tools(memory, actor_id)
        self.orchestrator = make("orchestrator", system, tools)

    def _colleague(self, name, description, agent):
        def ask(question: str) -> str:
            res = agent.ask(question)             # a fresh window: it holds only this question
            self.asked.append(res)
            return res.answer                     # only the answer goes back
        return T.Tool(name, description, ONE_QUESTION, ask)

    def ask(self, question: str):
        self.asked.clear()
        res = self.orchestrator.ask(question)
        for r in self.asked:                      # the price of the split: every window counts
            res.input_tokens += r.input_tokens
            res.output_tokens += r.output_tokens
            res.llm_calls += r.llm_calls
        return res
