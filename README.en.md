<div align="center">

# AgentScene3D

**One sentence in, a realistic Blender scene out**

[中文](README.md) | **English**

[![Code: MIT](https://img.shields.io/badge/code-MIT-23282d)](LICENSE)
[![Docs and images: CC BY 4.0](https://img.shields.io/badge/docs%20%26%20images-CC%20BY%204.0-23282d)](LICENSE-场景和文档.md)
[![Blender 5.x](https://img.shields.io/badge/Blender-5.x-a8482f)](https://www.blender.org/)

<img src="docs/images/suzhou-garden-wide.jpg" alt="Suzhou garden: a waterside hall, moon gate and hexagonal pavilion seen across the pond" width="100%">

</div>

AgentScene3D is a skill for coding agents. You describe a scene in one sentence; the agent models it in code, lights it, revises it over several rounds, and hands you a `.blend` file that renders on any other computer with Blender. Every image is rendered in Blender. No image generation model is involved.

## Results

<table>
  <tr>
    <th width="16%">Prompt</th>
    <th width="42%">Clay model</th>
    <th width="42%">Final render</th>
  </tr>
  <tr>
    <td align="center">A modern European-style room</td>
    <td><a href="docs/images/euro-room-clay.jpg"><img src="docs/images/euro-room-clay.jpg" alt="European room, clay model"></a></td>
    <td><a href="docs/images/euro-room.jpg"><img src="docs/images/euro-room.jpg" alt="European room, final render"></a></td>
  </tr>
  <tr>
    <td align="center">A Russian-style square</td>
    <td><a href="docs/images/russian-square-clay.jpg"><img src="docs/images/russian-square-clay.jpg" alt="Russian square, clay model"></a></td>
    <td><a href="docs/images/russian-square.jpg"><img src="docs/images/russian-square.jpg" alt="Russian square, final render"></a></td>
  </tr>
  <tr>
    <td align="center">A classical garden in Suzhou, China</td>
    <td><a href="docs/images/suzhou-garden-clay.jpg"><img src="docs/images/suzhou-garden-clay.jpg" alt="Suzhou garden, clay model"></a></td>
    <td><a href="docs/images/suzhou-garden.jpg"><img src="docs/images/suzhou-garden.jpg" alt="Suzhou garden, final render"></a></td>
  </tr>
</table>

The original prompts were in Chinese. Source code for all three scenes is in [`examples/`](examples).

## How it works

![Pipeline from a sentence to a finished scene](docs/images/pipeline.en.png)

[`SKILL.md`](SKILL.md) (in Chinese) spells out the requirements and acceptance criteria for each step.

## Installation

You need Blender 5.x and Python 3. So far it has only been tested on Windows, with Blender 5.3 and Python 3.12.

Clone the repository into your agent's skill directory. For GitHub Copilot CLI:

```powershell
git clone https://github.com/SuperAgentLab/AgentScene3D.git $HOME\.copilot\skills\agentscene3d
pip install -r $HOME\.copilot\skills\agentscene3d\requirements.txt
```

For Claude Code, use `$HOME\.claude\skills\agentscene3d` instead. If Blender is not in its default location, set the `BLENDER` environment variable to the full path of `blender.exe`.

## Usage

Start a new session and ask:

```text
Use agentscene3d to create a Russian-style square
```

Scenes are saved to `~\AgentScene3D\<scene name>\`, with everything you need to hand over in its `out\` folder. Copy the whole `out\` folder to another computer and double-click `render.bat` to render at 2560×1440. Without a GPU, run `.\render.bat --cpu`.

The Suzhou garden took about 70 minutes from prompt to verified result, on a 16-thread CPU with no GPU.

<details>
<summary>Render an example without an agent</summary>

```powershell
cd $HOME\.copilot\skills\agentscene3d
Copy-Item examples\russian-square $HOME\AgentScene3D\russian-square -Recurse
python engine\agentscene3d.py get $HOME\AgentScene3D\russian-square
python engine\agentscene3d.py preview $HOME\AgentScene3D\russian-square --cams hero
python engine\agentscene3d.py pack $HOME\AgentScene3D\russian-square
```

`get` downloads the assets from Poly Haven. Run `python engine\agentscene3d.py` to list all commands (help text is in Chinese).

</details>

## Limitations

- Static scenes only: no characters, animation or sound.
- Up close you can still tell it is a render, especially in the plants and rocks.
- Quality depends on the model driving the agent, and the same prompt gives a different scene each time.

## Acknowledgements

This project is adapted from [Jiangnan Hometown](https://github.com/garycaogan/gary-hometown-3d) by Gary (曹淦). Building scenes in code, measuring renders against real photographs, and revising from what the renders show all come from there, as does part of the engine code. The [original film](https://x.com/GaryAIytb/status/2135698097284194445) is well worth watching.

Thanks also to [Blender](https://www.blender.org/), to [Poly Haven](https://polyhaven.com/) for its CC0 assets, and to the photographers whose reference photos are on [Wikimedia Commons](https://commons.wikimedia.org/).

## License

Same as Jiangnan Hometown: code under [MIT](LICENSE), images and documentation under [CC BY 4.0](LICENSE-场景和文档.md).
