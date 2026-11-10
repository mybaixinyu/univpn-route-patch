# UniVPN Route Patch

> **Private personal archive / 个人私有存档**
>
> This repository contains a local patch utility for one UniVPNCS build. It is
> not affiliated with or supported by the UniVPN vendor.
>
> 本仓库保存一个针对特定 UniVPNCS 版本的本地补丁工具，与 UniVPN 厂商无关，也不受其支持。

## English

`patch_univpncs.py` changes the route-event filter in a supported UniVPNCS
binary. The patched client only takes its route-restore path when an IPv4
route event matches a route in its own route list.

The utility supports build `10781.19.0.1214` only. It identifies files by
whole-file SHA-256, verifies the expected bytes at the patch site, and checks
the patched output against its recorded SHA-256. Unknown or modified builds
are rejected.

### Usage

Check whether a file is the supported original, the patched build, or unknown:

```sh
python3 patch_univpncs.py status "/path/to/UniVPNCS"
```

Create a patched copy from a supported original:

```sh
python3 patch_univpncs.py apply "/path/to/original/UniVPNCS" "/path/to/UniVPNCS.patched"
```

Choose an output path different from the original: an existing file at the
output path is overwritten. The utility does not install or restart UniVPN.
Keep an untouched original and verify the resulting file before use.

### Caution

- Use only on software and devices you own or are authorized to administer.
- Modifying a VPN client can affect connectivity, traffic routing, and
  organizational security controls. Do not use this to evade network policy.
- This is an unofficial modification. It may stop working after a UniVPN
  update, and the vendor may not support modified clients.
- No UniVPN binaries, backups, or installer are included in this repository.

## 简体中文

`patch_univpncs.py` 会修改受支持版本 UniVPNCS 二进制文件中的路由事件筛选逻辑。补丁后的客户端仅在 IPv4 路由消息匹配其自身路由列表时，才进入恢复路由流程。

目前只支持 `10781.19.0.1214`。工具通过整个文件的 SHA-256 识别版本，校验补丁位置的原始字节，并验证输出文件的 SHA-256。未知版本或已修改的文件会被拒绝。

### 用法

检查文件是受支持的原版、已打补丁版本还是未知版本：

```sh
python3 patch_univpncs.py status "/path/to/UniVPNCS"
```

从受支持的原版生成补丁副本：

```sh
python3 patch_univpncs.py apply "/path/to/original/UniVPNCS" "/path/to/UniVPNCS.patched"
```

输出路径必须与原文件不同；如果目标文件已存在，工具会覆盖它。工具不会安装补丁或重启 UniVPN。请保留未经修改的原文件，并在使用前验证输出文件。

### 注意事项

- 仅用于你拥有或获准管理的软件和设备。
- 修改 VPN 客户端可能影响连接、流量路由和组织安全控制；不得用于规避网络策略。
- 这是非官方修改。UniVPN 更新后补丁可能失效，厂商也可能不支持修改后的客户端。
- 本仓库不包含 UniVPN 二进制文件、备份或安装器。
