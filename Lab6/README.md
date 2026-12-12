# Lab 6: Implementing CrewAI Role-Based Agents with Task Coordination

**Course:** BDA403-6N Agentic AI | **Class:** 6BDA | **Unit 3**  
**LLM Backend:** NVIDIA NIM (`openai/nvidia/nemotron-3.5-lightning-30b-a3b` via `https://integrate.api.nvidia.com/v1`)

## Folder Contents
- `lab6_crew.ipynb` — Complete, executed CrewAI notebook (Tasks 1–5)
- `outputs/riya_plan.md` — Final 14-day study plan from `Process.sequential`
- `outputs/riya_plan_hierarchical.md` — 14-day study plan from `Process.hierarchical`
- `outputs/crew_log.txt` — Full CrewAI execution log (`output_log_file`)
- `screenshots/` — Terminal/notebook screenshots with system username & timestamp

## Agent & Task Design

| Agent | Role | Goal | Task | Context Received |
| :--- | :--- | :--- | :--- | :--- |
| `job_analyst` | Job Market Analyst | Extract top 5 required skills from the job post | `analyze_job_task` | None (`{job_post}` input) |
| `gap_advisor` | Skill Gap Advisor | Compare required skills with Riya's profile & rank gaps | `skill_gap_task` | `analyze_job_task` output + `{profile}` |
| `study_coach` | Study Plan Coach | Build a 14-day study plan for the gaps | `study_plan_task` | `skill_gap_task` output + `{profile}` |
| `placement_officer` | Placement Officer (Manager) | Coordinate and review all specialist tasks | Manages all tasks (Hierarchical) | Delegates & reviews all 3 tasks |

## Observability Summary
- **Execution Log:** Saved to `outputs/crew_log.txt` via `output_log_file`.
- **Task Callback:** `log_task_completion` printed each completed task's agent and output preview.
- **Usage Metrics & Timing:**
  - **Sequential:** `70.48s` | `total_tokens=33,540` (`prompt=5,535`, `completion=28,005`)
  - **Hierarchical:** `146.43s` | `total_tokens=153,924` (`prompt=55,588`, `completion=98,336`)

## Comparison: Sequential vs Hierarchical (163 words)
Both processes produced strong 14-day study plans, but with clear trade-offs in structure, cost, and execution time. The **sequential** run completed in **70.48s** using **33,540 tokens** and generated a detailed, multi-step 152-line daily guide (`outputs/riya_plan.md`). Each agent executed once in fixed order, passing its output forward via `context`.

The **hierarchical** run took **146.43s** (~2.1x longer) and consumed **153,924 tokens** (~4.6x more) because the `Placement Officer` manager coordinated every stage, delegated tasks to the three specialists, and reviewed their outputs before finalizing. Delegation was clearly visible in the `task_callback` logs—every completed task was reported through `Placement Officer`—and in the verbose manager reasoning where it invoked `Delegate work to coworker` for the `Job Market Analyst`, `Skill Gap Advisor`, and `Study Plan Coach`.

Overall, the **hierarchical** process gave the cleaner, better-structured plan (`outputs/riya_plan_hierarchical.md`) with a concise 14-day table and explicit High/Medium/Low priority coverage, whereas **sequential** was faster, cheaper, and more predictable for a straightforward 3-step pipeline.
