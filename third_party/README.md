# 第三方官方仓库存放目录

运行根目录下的 `./scripts/setup_env.sh` 后，以下智元官方仓库会自动拉取到本目录（已在 `.gitignore` 中忽略，不会提交到本仓库）：

- `third_party/agilink_omnihand_sdk`
- `third_party/agilink_omnihand_description`

拉取完成后，请按 `third_party/agilink_omnihand_sdk/README_zh_cn.md` 指引在 `.venv` 中安装对应架构（`linux/x64`）的 `omnihand` Python 包并执行一次 `sudo ./setup_udev.sh`。
