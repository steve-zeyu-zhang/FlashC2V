<p align="center">
  <img src="assets/banner.svg" alt="Token Poor? GPU Poor? Try FlashC2V" width="100%">
</p>

<h1 align="center">FlashC2V: An Affordable Code-to-Video Toolkit</h1>

FlashC2V turns code into video. A coding agent writes a Blender scene, Blender renders it, and a video diffusion model can then make the result look photographic.
The diffusion step is optional: the Blender film is already a complete video with sound.

[1. Environment](#1-environment-set-up) · [2. Quick try](#2-quick-try) · [3. Supported modes](#3-supported-modes) · [4. Diffusion render](#4-diffusion-render-optional) · [5. LLMs and API](#5-llms-and-api) · [6. Real 3D models](#6-real-3d-models-and-textures) · [7. Super-resolution](#7-super-resolution) · [8. Acknowledgements](#8-acknowledgements) · [9. Citation](#9-citation)

## 1. Environment set-up

You need Linux, an NVIDIA GPU, Python 3.12, `ffmpeg`, `jq`, `g++` and the DejaVu fonts.

```bash
git clone https://github.com/steve-zeyu-zhang/FlashC2V
cd FlashC2V
bash env/blender.sh          # Blender 4.5.18 and the Python packages of the scenes
source env/activate.sh       # in every new shell
```

This is enough for pure Blender rendering. Every other part has its own environment, so install only what you use:

| Command | Installs | Used for |
|---|---|---|
| `bash env/magi2.sh` | MAGI-2 with our patch | MAGI-2 in BF16 and NVFP4 |
| `bash env/ltx.sh` | LTX-2.5 | LTX-2.5 in BF16 and NVFP4 |
| `bash env/sr.sh` | diffusers | super-resolution, joining the clips, MiniMax-H3 in BF16 |
| `bash env/fasth3.sh` | FastVideo | MiniMax-H3 in NVFP4 |

`env/magi2.sh` and `env/ltx.sh` compile CUDA code and need `CUDA_HOME` to point to a CUDA 12.8 toolkit. `env/fasth3.sh` needs a driver for CUDA 13. NVFP4 needs a Blackwell GPU for LTX-2.5 and MiniMax-H3.

## 2. Quick try

The *Wandering Earth* scene is fully procedural and needs no downloads:

```bash
bash scenes/wandering_earth/render.sh layout   # fast preview without textures
bash scenes/wandering_earth/render.sh final    # full render with sound
```

The videos are written to `scenes/wandering_earth/out/`.

The three city scenes need map data and camera paths. Both are in our dataset [SteveZeyuZhang/FlashC2V](https://huggingface.co/datasets/SteveZeyuZhang/FlashC2V). Download one scene and copy its files to where the scripts look for them:

```bash
S=berkeley                   # or seoul, shinjuku
hf download SteveZeyuZhang/FlashC2V --repo-type dataset --local-dir . \
  --include "example-asset/$S/*" --exclude "*.gml"

mkdir -p scenes/$S/data scenes/$S/out
cp example-asset/$S/map/* scenes/$S/data/
cp example-asset/$S/blender/camera.json scenes/$S/out/
```

`--exclude "*.gml"` skips 6 GB of original CityGML files of Shinjuku, which the scene does not need.

For `seoul`, the scene in this repository is a shorter one with its own camera path, so also run:

```bash
cp example-asset/seoul/blender/camera_28s.json scenes/seoul/out/camera.json
```

Then render the scene:

```bash
bash scenes/$S/render.sh layout
bash scenes/$S/render.sh final
```

The dataset has a folder for each of our five example scenes:

```
example-asset/
├── wandering_earth/   blender/  original/
├── berkeley/          blender/  map/  photos/
├── seoul/             blender/  map/  photos/
├── shinjuku/          blender/  map/  photos/
└── avengers/          blender/  photos/  original/
```

`map/` holds the 3D map data, `photos/` the real photographs with their sources, `blender/` the Blender project files, and `original/` the film clips that we rebuilt. To open a scene in Blender without running any code, download its `.blend` file. We do not own the maps, photographs and film clips; the [dataset card](https://huggingface.co/datasets/SteveZeyuZhang/FlashC2V) lists their sources and terms.

**Complete examples.** The scripts below built our three city scenes in `scenes/<name>/data/`. Use them to make the map data yourself instead of downloading it; the camera paths still come from the dataset. They go further than [`search.py`](#6-real-3d-models-and-textures), for example with roofs from lidar in Berkeley and facade textures in Shinjuku:

```bash
# Berkeley: OpenStreetMap, USGS lidar, NAIP aerial photo, Overture Maps
python cities/berkeley_download.py && python cities/berkeley_convert.py
python cities/far_background.py berkeley && python cities/berkeley_far.py

# Shinjuku: PLATEAU buildings with textures (several GB), GSI aerial photo, OpenStreetMap
python cities/shinjuku_download.py && python cities/shinjuku_convert.py
python cities/shinjuku_far.py && python cities/far_background.py shinjuku

# Seoul: Overture Maps, GlobalBuildingAtlas, OpenStreetMap
python cities/seoul.py && python cities/far_background.py seoul
```

## 3. Supported modes

FlashC2V has four modes. Click one to see how it works.

| Mode | You give | You get | 3D scene |
|---|---|---|---|
| Code2Video | a text brief | a new film | yes |
| Reference2Video | a video | the same shot rebuilt as an editable 3D scene | yes |
| Video editing | a video and pictures of the change | the same video with the change | yes |
| Storytelling | a story and pictures of the characters | a film of several shots | no |

<details>
<summary><b>Code2Video</b>: build a video from scratch</summary>

<br>

The agent writes a Blender scene from your brief. The Blender film is already a finished video, and a diffusion model can make it photographic.

1. Write `my_scene/BRIEF.md` and, for a real place, collect [real 3D data](#6-real-3d-models-and-textures).
2. Let the [agent](#5-llms-and-api) build the scene:
   ```bash
   bash scripts/agent.sh my_scene "Read BRIEF.md and build the video with the skill in skill/SKILL.md."
   ```
3. Optional: copy [`examples/code2video.json`](examples/code2video.json), fill it in and render it:
   ```bash
   bash render/magi2.sh nvfp4 plan.json
   ```

Examples: `scenes/berkeley`, `scenes/seoul`, `scenes/shinjuku`.

</details>

<details>
<summary><b>Reference2Video</b>: rebuild a video as a 3D scene (inverse graphics)</summary>

<br>

The agent watches a video and works out the camera, the objects and the timing behind it. The result is a Blender scene that follows the original and that you can edit.

1. Put the video into the working folder as `reference.mp4`. In `BRIEF.md`, ask for a scene with the same camera path, length, size and frame rate.
2. Let the agent build the scene:
   ```bash
   bash scripts/agent.sh my_reference "Read BRIEF.md and rebuild reference.mp4 with the skill in skill/SKILL.md."
   ```
3. Optional: copy [`examples/reference2video.json`](examples/reference2video.json) and render it. The layout gives the movement, and keyframes of the original video give the look:
   ```bash
   python flashc2v/prepare.py plan.json
   bash render/magi2.sh nvfp4 plan.json      # or render/ltx.sh, render/h3.sh
   ```

Example: `scenes/wandering_earth`.

</details>

<details>
<summary><b>Video editing</b>: change something in a video, for example replace a character</summary>

<br>

To replace a character, the model gets three things: a Blender layout with the new character in the same pose and place, the original video for light and movement, and pictures of the new character.

1. Let the agent rebuild the shot as in Reference2Video, but with the new character. Only the `layout` pass is needed.
2. Collect a few clear pictures of the new character, for example one of the face and one of the whole body.
3. Copy [`examples/video_editing.json`](examples/video_editing.json). Mark every segment that begins after a cut with `"cut": true` and describe its first frame in `still`. In this mode, `end` is the first frame that no longer belongs to the segment.
4. Render it:
   ```bash
   bash render/magi2.sh nvfp4 plan.json
   ```

Then join the segments as in step 4 of [chapter 4](#4-diffusion-render-optional). The same steps work for other changes, such as a costume, a vehicle or a building. Only use videos and pictures of people that you have the right to use, and label the result as AI-generated.

</details>

<details>
<summary><b>Storytelling</b>: tell a story in several shots</summary>

<br>

This mode has no 3D scene. Pictures of the characters and places keep them the same from shot to shot.

1. Write the story as a list of shots, and prepare one picture for each character and place.
2. Copy [`examples/storytelling.json`](examples/storytelling.json). Each segment is one shot with its own length, prompt and references. `image` sets the first frame if you need an exact start.
3. Render the shots and join them:
   ```bash
   bash render/magi2.sh nvfp4 plan.json
   cd runs/my_story/magi2_nvfp4
   printf "file '%s'\n" $(ls seg_*.mp4 | sort -V) > shots.txt
   ffmpeg -f concat -safe 0 -i shots.txt -c copy film.mp4
   ```

</details>

## 4. Diffusion render (optional)

**Without diffusion**, stop here: `scenes/<name>/out/final.mp4` is the finished pure Blender video.

**With diffusion**, choose one of three models. Each has BF16 weights and smaller NVFP4 weights.

| Model | BF16 | NVFP4 | Command |
|---|---|---|---|
| MAGI-2 | [sand-ai/MAGI-2](https://huggingface.co/sand-ai/MAGI-2) | [mesmertech/MAGI-2-NVFP4](https://huggingface.co/mesmertech/MAGI-2-NVFP4) | `render/magi2.sh` |
| LTX-2.5 | [ltx-2.5-22b-distilled-transformer-bf16](https://huggingface.co/Lightricks/LTX-2.5/blob/main/diffusion_models/ltx-2.5-22b-distilled-transformer-bf16.safetensors) | [ltx-2.5-22b-distilled-transformer-nvfp4](https://huggingface.co/Lightricks/LTX-2.5/blob/main/diffusion_models/ltx-2.5-22b-distilled-transformer-nvfp4.safetensors) | `render/ltx.sh` |
| MiniMax-H3 | [MiniMaxAI/MiniMax-H3](https://huggingface.co/MiniMaxAI/MiniMax-H3) | [FastVideo/FastH3-Omni-NVFP4-QAD](https://huggingface.co/FastVideo/FastH3-Omni-NVFP4-QAD) | `render/h3.sh` |

LTX-2.5 also uses the [Layout-To-Render IC-LoRA](https://huggingface.co/Lightricks/LTX-2.5-22b-IC-LoRA-Layout-To-Render), and MiniMax-H3 in BF16 uses an [8-step LoRA](https://huggingface.co/lightx2v/Minimax-H3-Turbo-Fusion). The download script fetches them too.

**Step 1.** Download the weights. The names are `magi2-bf16`, `magi2-nvfp4`, `ltx-bf16`, `ltx-nvfp4`, `h3-bf16` and `h3-nvfp4`. LTX-2.5 asks you to accept its licence on Hugging Face and to run `hf auth login` first. MAGI-2 in BF16 is almost 1 TB.

```bash
python scripts/download_weights.py magi2-nvfp4
```

**Step 2.** Write a plan. Copy the example of your [mode](#3-supported-modes) from [`examples/`](examples) and fill in your own prompts and reference pictures. The fields are:

| Field | Meaning |
|---|---|
| `mode` | `code`, `reference`, `edit` or `story` |
| `layout`, `final` | the two Blender videos |
| `reference` | the original video; keyframes are taken from it, or from `final` without it |
| `segments` | shots of the film; `start` and `end` are frame numbers, and neighbours share one frame |
| `keyframes` | frames that LTX-2.5 and MiniMax-H3 get as pictures |
| `references` | your pictures or videos for MAGI-2; the prompt calls all references `ref_1`, `ref_2`, ..., and the examples show the order |
| `strength` | MAGI-2 in the mode `code` only: the step (of 16) to start from; a higher value stays closer to the Blender film |
| `prompt`, `prompt_h3` | the prompt, and an optional one in the format of MiniMax-H3 |

For LTX-2.5, `end - start` has to be a multiple of 8.

**Step 3.** Render the segments with one of the models. MAGI-2 supports all four modes; LTX-2.5 and MiniMax-H3 support `code` and `reference`.

```bash
# MAGI-2 on all visible GPUs
bash render/magi2.sh nvfp4 plan.json

# LTX-2.5 or MiniMax-H3 on one GPU
python flashc2v/prepare.py plan.json
bash render/ltx.sh nvfp4 plan.json
bash render/h3.sh nvfp4 plan.json
```

Use `bf16` in place of `nvfp4` for the BF16 weights. If MAGI-2 in BF16 does not fit on your GPUs, set `RESIDENT=8` to keep only 8 expert layers on the GPU and stream the others from host memory.

**Step 4.** Join the segments (all modes except `story`). This also restores the size, frame rate and length of the Blender film, and needs `env/sr.sh` and the `sr` weights (see [chapter 7](#7-super-resolution)):

```bash
bash flashc2v/finish.sh plan.json runs/berkeley/final.mp4 runs/berkeley/magi2_nvfp4/seg_{0,1,2}.mp4
```

## 5. LLMs and API

The scenes are written by a coding agent with the [nano-code2video](https://github.com/NVlabs/nanolize/tree/main/nano-code2video) skill. The skill is plain text, so any LLM works if its agent can load skills, edit files and run Blender. We used **GPT-6.3 Astra** through the [Codex CLI](https://github.com/openai/codex), and the example below does the same.

**Step 1.** Install the Codex CLI and set your API key. Keep the key in the environment and never commit it.

```bash
npm install -g @openai/codex
export CODEX_API_KEY="<your OpenAI API key>"
```

**Step 2.** Describe your video in a text file, for example `my_scene/BRIEF.md`: what happens, how long it is, how the camera moves, and that `bash render.sh layout` and `bash render.sh final` should write the two videos to `out/`.

**Step 3.** Start the agent:

```bash
bash scripts/agent.sh my_scene "Read BRIEF.md and build the video with the skill in skill/SKILL.md."
```

The script downloads the skill, copies it into the folder and runs `gpt-6.3-astra` with `xhigh` reasoning effort. Two variables change this:

```bash
MODEL=gpt-6.3-astra EFFORT=high bash scripts/agent.sh my_scene "Make the camera slower in the second half."
```

By default the agent can only write inside its folder. If this sandbox blocks the GPU on your machine, run the script inside a container and set `SANDBOX=danger-full-access`.

**Other LLMs.** Codex can use any provider with an API compatible with OpenAI Responses. Add it to `~/.codex/config.toml`:

```toml
model_provider = "my_provider"

[model_providers.my_provider]
name = "My provider"
base_url = "https://<your provider>/v1"
env_key = "MY_PROVIDER_API_KEY"
wire_api = "responses"
```

Then export `MY_PROVIDER_API_KEY` and set `MODEL` to a model of that provider. With another coding agent, copy [`nano-code2video/skill`](https://github.com/NVlabs/nanolize/tree/main/nano-code2video/skill) into its skills folder and give it the same brief.

## 6. Real 3D models and textures

A scene looks real when the agent works with real data instead of guessing. This chapter shows how to find maps, terrain, 3D buildings and photographs of any place. All commands are in [`cities/search.py`](cities/search.py) and need no account or API key.

**Step 1. Find the coordinates of the place.**

```bash
python cities/search.py place "Sather Tower, Berkeley"
# 37.8720601 -122.2578318 The Campanile (Sather Tower), Campanile Esplanade, ...
```

**Step 2. Download the map, the terrain, a satellite photo and the 3D buildings.** The radius is in metres.

```bash
D=my_scene/data
python cities/search.py map       37.8720 -122.2578 $D --radius 1000   # roads, railways, trees, parks
python cities/search.py terrain   37.8720 -122.2578 $D --radius 1000   # height of the ground
python cities/search.py aerial    37.8720 -122.2578 $D --radius 5000   # satellite photo, 10 m per pixel
python cities/search.py buildings 37.8720 -122.2578 $D --radius 1000   # 3D blocks with real outlines and heights
```

Run `terrain` before `buildings`, so that the buildings stand on the ground.

| File | Content | Source |
|---|---|---|
| `osm.json` | roads, railways, trees, parks and building tags | OpenStreetMap |
| `ground.npz` | terrain grid | AWS Terrain Tiles |
| `aerial.jpg` | satellite photo with few clouds | Sentinel-2, Planetary Computer |
| `city.npz`, `buildings.json` | building triangles; name, height and footprint of every building | Overture Maps |

All files share the same local metres (x east, y north, z up), so they fit together in Blender.

**Step 3. Look for better 3D models.** Some places have laser scans or city models with real facade textures:

```bash
python cities/search.py models 35.6896 139.6950
# PLATEAU: ... buildings up to LOD 2 https://...citygml_1_op.zip
```

The command checks USGS lidar in the USA and PLATEAU in Japan. In PLATEAU, LOD 2 means real roof shapes, often with facade textures. For other countries, search the web for the name of the city with `CityGML`, `3D city model` or `LiDAR open data`.

**Step 4. Find real photographs.** They show the agent the materials, signs and light of the place, and they can also be `references` for MAGI-2 in [chapter 4](#4-diffusion-render-optional).

```bash
python cities/search.py photos my_scene/photos "Sather Tower Berkeley" "Sather Gate" "UC Berkeley aerial"
```

The photos come from Wikimedia Commons. `list.json` keeps the author, licence and link of each one. Search for one landmark at a time, and add words such as `night`, `aerial` or `street` to get the right view. Look through the results and delete the photos that do not fit. If you add photos from other websites, check their licence first.

**Step 5. Tell the agent to use the data.** Name the folders `data/` and `photos/` in your brief ([chapter 5](#5-llms-and-api)), and say which building or street matters most.

For complete examples, see the city scripts in [chapter 2](#2-quick-try). The data keeps the licences of its sources, so credit them when you publish a video.

## 7. Super-resolution

[Kandinsky VSR 2.0](https://huggingface.co/kandinskylab/Kandinsky-6.0-VSR-2.0-distilled2steps-Diffusers) enlarges a video by 2 or 4 times in two steps:

```bash
bash env/sr.sh
python scripts/download_weights.py sr
envs/diffusers/bin/python flashc2v/sr.py input.mp4 output.mp4 --scale 2
```

`flashc2v/finish.sh` runs it by itself when the clips are smaller than the Blender film.

## 8. Acknowledgements

- [nano-code2video](https://github.com/NVlabs/nanolize/tree/main/nano-code2video) is the skill that teaches the agent to write videos as code.
- [Blender](https://www.blender.org/) renders all scenes.
- [MAGI-2](https://github.com/SandAI-org/MAGI-2) is the video model by Sand AI.
- [MAGI-2-NVFP4](https://huggingface.co/mesmertech/MAGI-2-NVFP4) provides the 4-bit weights of MAGI-2.
- [LTX-2.5](https://github.com/Lightricks/LTX-2) is the video model by Lightricks.
- [MiniMax-H3](https://huggingface.co/MiniMaxAI/MiniMax-H3) is the video model by MiniMax.
- [FastVideo](https://github.com/hao-ai-lab/FastVideo) provides the fast NVFP4 version of MiniMax-H3.
- [LightX2V](https://huggingface.co/lightx2v/Minimax-H3-Turbo-Fusion) provides the 8-step LoRA of MiniMax-H3.
- [Kandinsky VSR 2.0](https://huggingface.co/kandinskylab/Kandinsky-6.0-VSR-2.0-distilled2steps-Diffusers) is the super-resolution model.
- [Diffusers](https://github.com/huggingface/diffusers) runs MiniMax-H3 and Kandinsky VSR 2.0.
- [OpenStreetMap](https://www.openstreetmap.org/copyright) contributors provide footprints, roads and trees.
- [Overture Maps](https://overturemaps.org/) provides building footprints and heights.
- [PLATEAU](https://www.mlit.go.jp/plateau/) provides the textured 3D models of Shinjuku.
- [GlobalBuildingAtlas](https://github.com/zhu-xlab/GlobalBuildingAtlas) provides building heights for Seoul.
- [USGS 3DEP](https://www.usgs.gov/3d-elevation-program) provides the lidar scan of Berkeley.
- [Sentinel-2](https://planetarycomputer.microsoft.com/dataset/sentinel-2-l2a) provides the satellite photos, through the Planetary Computer.
- [Terrain Tiles](https://registry.opendata.aws/terrain-tiles/) provide the terrain.
- [Wikimedia Commons](https://commons.wikimedia.org/) provides openly licensed photographs.
- [GSI](https://maps.gsi.go.jp/development/ichiran.html) provides the aerial photo of Shinjuku.

Every model keeps its own licence. MAGI-2 is for non-commercial use only, and [`patches/magi2.patch`](patches/magi2.patch) is a modification of its code under the [same licence](https://github.com/SandAI-org/MAGI-2/blob/main/LICENSE).

## 9. Citation

```bibtex
@misc{zhang2026flashc2v,
  title        = {FlashC2V: An Affordable Code-to-Video Toolkit},
  author       = {Zhang, Zeyu},
  year         = {2026},
  howpublished = {GitHub repository},
  url          = {https://github.com/steve-zeyu-zhang/FlashC2V}
}
```
