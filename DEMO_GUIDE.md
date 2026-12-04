# Demo guide (viva)

## Before the viva (once, with internet)
1. Plug in the charger. Close Chrome tabs and other heavy apps; the models need the CPU.
2. Double-click `start.bat` once to check it starts. Close it again with Ctrl+C.

## Start the demo (no internet needed)
1. Double-click `D:\Projects\gmp-rag\start.bat`.
2. Wait until the window says `Open http://127.0.0.1:8000`. The page opens by itself (about 30 s).
3. The console on the page must say **LIVE**. If it says OFFLINE, the server is not running: look at the black window for an error.

## What to show (5 minutes)
1. **Cached question (instant).** Click "Can a lab keep retesting a sample until it gets a passing result?". Choose *both, side by side*. Both answers appear in under a second, with [S1] citations and the five passages below.
2. **Refusal.** Click "Within how many days must a full OOS investigation be completed?". qwen says *Not found in the provided manuals*; llama invents "3 working days". This is the main finding: the bigger model is safer.
3. **Fresh question (real time).** Type your own, for example *Who should approve specifications under ICH Q7?*, choose llama (fast). Point out the steps: retrieve, gate, read (about 30 s on the CPU), then the words stream in.
4. **Replay.** Click *Rule lookup Q17*, press *Replay in real time*, pick 10x. This is a real recorded run.
5. Scroll down: **Results** (Recall@5 0.80 for hybrid retrieval, significant), **Errors** (6 types).

## If something goes wrong
| Problem | Fix |
|---|---|
| Page says OFFLINE | Run `start.bat` again; keep its window open |
| "Error ... Is Ollama running?" | Open Ollama from the Start menu, then ask again |
| Answer is slow | Normal for a new question: about 30 s (llama) or 70 s (qwen). Use the example questions; they are cached |
| "Could not reach the Hub ... Using cached" | Normal: it works offline from the local copy |
| Port 8000 in use | An old server is still running: close its window or restart the laptop |

## Files to know
- Report: `report/Report_Muhammad_Fawad_Ul_Haq.pdf`
- Code: `src/` (pipeline), `eval/` (evaluation), `server.py` (website), `results/` (all numbers)
- Shareable page (replays only): https://claude.ai/artifact/4VkZhM2kSa9bzqfciW4kmR
