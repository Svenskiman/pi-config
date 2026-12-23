# Pi config

My personal configuration for Pi, the coding agent.

This repo holds my Pi setup, public skills, prompts, extensions, permissions and installed packages. I use it with Pi Web for running sessions and browsing history, and with Open Artifacts for creating live documents, diagrams and pages.

![Pi Web](assets/pi-web.png)

### Models served from DGX Spark:

<table border="1" cellspacing="0" cellpadding="6">
<tr><th>Type</th><th>Model</th><th>Context</th><th>Quant</th></tr>
<tr><td rowspan="2">DeepSeek</td><td>V4.1 Flash</td><td>1M</td><td>EXL3 1.55 bpw (mul1)</td></tr>
<tr><td>V4 Flash</td><td>384k</td><td>EXL3 3.0 bpw (mcg)</td></tr>
<tr><td rowspan="3">Qwen</td><td>3.8 Flash Next</td><td>262k</td><td>NVFP4 experts / MXFP8 (FP4 QAD) + ablit overlay</td></tr>
<tr><td>3.8 27B</td><td>262k</td><td>NVFP4</td></tr>
<tr><td>3.5 122B</td><td>262k</td><td>INT4-AutoRound</td></tr>
</table>
