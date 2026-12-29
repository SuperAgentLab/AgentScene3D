<div align="center">

# AgentScene3D

**一句话，生成一个写实的 Blender 三维场景**

**中文** | [English](README.en.md)

[![代码 MIT](https://img.shields.io/badge/代码-MIT-23282d)](LICENSE)
[![图文 CC BY 4.0](https://img.shields.io/badge/图文-CC%20BY%204.0-23282d)](LICENSE-场景和文档.md)
[![Blender 5.x](https://img.shields.io/badge/Blender-5.x-a8482f)](https://www.blender.org/)

<img src="docs/images/suzhou-garden-wide.jpg" alt="苏州园林：隔水看水榭、月洞门和六角亭" width="100%">

</div>

AgentScene3D 是一个给编程智能体用的 skill。你给一句描述，智能体写代码建模、布光、反复修改，最后交出一个 `.blend` 文件，拷到别的电脑也能渲染。画面全部由 Blender 渲染，不经过生图模型。

## 效果

<table>
  <tr>
    <th width="16%">输入</th>
    <th width="42%">白模</th>
    <th width="42%">成片</th>
  </tr>
  <tr>
    <td align="center">一个现代化欧式风格的房间</td>
    <td><a href="docs/images/euro-room-clay.jpg"><img src="docs/images/euro-room-clay.jpg" alt="欧式房间白模"></a></td>
    <td><a href="docs/images/euro-room.jpg"><img src="docs/images/euro-room.jpg" alt="欧式房间成片"></a></td>
  </tr>
  <tr>
    <td align="center">一个俄罗斯风格的广场</td>
    <td><a href="docs/images/russian-square-clay.jpg"><img src="docs/images/russian-square-clay.jpg" alt="俄罗斯广场白模"></a></td>
    <td><a href="docs/images/russian-square.jpg"><img src="docs/images/russian-square.jpg" alt="俄罗斯广场成片"></a></td>
  </tr>
  <tr>
    <td align="center">一个中国苏州的园林景观</td>
    <td><a href="docs/images/suzhou-garden-clay.jpg"><img src="docs/images/suzhou-garden-clay.jpg" alt="苏州园林白模"></a></td>
    <td><a href="docs/images/suzhou-garden.jpg"><img src="docs/images/suzhou-garden.jpg" alt="苏州园林成片"></a></td>
  </tr>
</table>

三个场景的源码都在 [`examples/`](examples)。

## 流程

![从一句话到成品的流程](docs/images/pipeline.png)

每一步的具体要求和验收标准写在 [`SKILL.md`](SKILL.md)。

## 安装

需要 Blender 5.x 和 Python 3，目前只在 Windows 上测试过（Blender 5.3、Python 3.12）。

把仓库克隆到智能体的 skill 目录，以 GitHub Copilot CLI 为例：

```powershell
git clone https://github.com/SuperAgentLab/AgentScene3D.git $HOME\.copilot\skills\agentscene3d
pip install -r $HOME\.copilot\skills\agentscene3d\requirements.txt
```

Claude Code 换成 `$HOME\.claude\skills\agentscene3d`。Blender 不在默认位置时，把环境变量 `BLENDER` 设为 `blender.exe` 的完整路径。

## 使用

新开一个会话，直接说：

```text
用 AgentScene3D 生成一个俄罗斯风格的广场
```

场景默认放在 `~\AgentScene3D\<场景名>\`，要交付的东西都在其中的 `out\`。拷走整个 `out\`，双击 `render.bat` 就能渲染，默认 2560×1440；没有显卡就运行 `.\render.bat --cpu`。

苏州园林从一句话到验证完用了约 70 分钟，机器是 16 线程 CPU，没有显卡。

<details>
<summary>不经过智能体，直接渲染范例</summary>

```powershell
cd $HOME\.copilot\skills\agentscene3d
Copy-Item examples\russian-square $HOME\AgentScene3D\russian-square -Recurse
python engine\agentscene3d.py get $HOME\AgentScene3D\russian-square
python engine\agentscene3d.py preview $HOME\AgentScene3D\russian-square --cams hero
python engine\agentscene3d.py pack $HOME\AgentScene3D\russian-square
```

`get` 会从 Poly Haven 下载素材。全部命令见 `python engine\agentscene3d.py`。

</details>

## 局限

- 只做静态场景，没有人物、动画和声音。
- 近看仍能认出是渲染图，植物和石头最明显。
- 效果取决于所用的模型，同一句话每次生成的场景也不一样。

## 致谢

本项目改自 Gary 曹淦的[江南老家](https://github.com/garycaogan/gary-hometown-3d)。用代码搭场景、拿真照片当尺子、对着渲图反复修改，这些做法都来自那里，引擎的部分代码也是。推荐去看[原片](https://x.com/GaryAIytb/status/2135698097284194445)。

同时感谢 [Blender](https://www.blender.org/)、[Poly Haven](https://polyhaven.com/) 的 CC0 素材，以及 [Wikimedia Commons](https://commons.wikimedia.org/) 上参考照片的拍摄者。

## 许可

与江南老家一致：代码 [MIT](LICENSE)，图片和文档 [CC BY 4.0](LICENSE-场景和文档.md)。
