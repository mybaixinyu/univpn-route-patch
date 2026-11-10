# UniVPN Route Patch

> **Private personal archive**
>
> This repository contains a local patch utility for one UniVPNCS build. It is
> not affiliated with or supported by the UniVPN vendor.
>

## English

`patch_univpncs.py` changes the route-event filter in a supported UniVPNCS
binary. The patched client only takes its route-restore path when an IPv4
route event matches a route in its own route list.

### Background and problem

UniVPNCS listens for route changes through macOS `PF_ROUTE`. The observed
`Handler route massage` path treated each eligible ADD, DELETE, or CHANGE
notification from another live process as a reason to restore its routes. It
did not check the address family or whether the destination belonged to a
route managed by UniVPN. As a result, unrelated route activity could trigger
route deletion and re-addition by the VPN client.

One observed trigger was Bonjour/AWDL discovery: `wifip2pd` and the kernel
reported IPv6 link-local route changes, and the unpatched handler restored
routes in response. In one earlier baseline observation, 18 such notifications
corresponded to 18 route-restoration operations. This is one notification
causing one restoration, not an infinite self-triggering loop; the client's
own short-lived `route` child processes were filtered separately.

### Patch behavior and verification

The patched handler continues to ignore unrelated notifications and only
restores routes when an IPv4 destination matches an address or network in
UniVPN's own route list. The zero result from applying a host-route mask is
excluded, so unrelated default-route changes do not count as a match.

On the patched build, the recorded checks found:

- 16–18 AWDL/IPv6 route notifications: zero route restorations.
- Unrelated IPv4 route additions/removals and a default-route probe: zero
  restorations.
- A live test process changing a route that matched a UniVPN-managed route:
  one restoration for each matching add or delete.
- Shadowrocket route changes, network switching, and sleep/wake: zero
  handler-triggered restorations; the VPN recovered and its managed routes
  remained present. During network switching, the client independently
  reconnected without a route restoration.

These are observations on one Mac and the supported client build, not a
guarantee for every UniVPN version or environment. In particular, this patch
only addresses the `Handler route massage` restoration path; other UniVPN
route-management paths are outside its scope.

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
  update, which may replace the modified client; the vendor may not support
  modified clients.
- No UniVPN binaries, backups, or installer are included in this repository.

## 简体中文

`patch_univpncs.py` 会修改受支持版本 UniVPNCS 二进制文件中的路由事件筛选逻辑。补丁后的客户端仅在 IPv4 路由消息匹配 UniVPN 自身路由列表中的路由时，才进入路由恢复流程。

### 背景与问题

UniVPNCS 通过 macOS `PF_ROUTE` 监听路由变化。观察到的 `Handler route massage` 处理路径会把其他存活进程发出的、符合条件的 ADD、DELETE 或 CHANGE 消息都当作恢复路由的理由；它不会检查地址族，也不会确认目的地址是否属于 UniVPN 管理的路由。因此，无关的路由变化也可能让 VPN 客户端删除并重新添加自己的路由。

观察到的一个触发源是 Bonjour/AWDL 发现：`wifip2pd` 和内核报告 IPv6 链路本地路由变化，未打补丁的处理器也因此恢复路由。在一次补丁前的基线观察中，18 条此类通知对应了 18 次路由恢复。这是每条通知触发一次恢复，并非无限自触发循环；客户端自己启动的短命 `route` 子进程会由另一项既有检查过滤。

### 补丁行为与验证

补丁后的处理器会继续忽略无关通知；只有 IPv4 目的地址匹配 UniVPN 自身路由列表中的地址或网段时，才恢复路由。应用主机路由掩码后结果为零的情况会被排除，因此无关的默认路由变化不会算作匹配。

补丁版本的记录测试结果：

- 16–18 条 AWDL/IPv6 路由通知：路由恢复 0 次。
- 无关 IPv4 路由增删及默认路由探测：路由恢复 0 次。
- 存活的测试进程变更一条与 UniVPN 自有路由匹配的路由：每次匹配的添加或删除各触发 1 次恢复。
- Shadowrocket 路由变更、网络切换和睡眠/唤醒：`Handler route massage` 触发的路由恢复均为 0 次；VPN 恢复正常且自有路由仍在。网络切换时客户端自行重连，但没有触发路由恢复。

这些结果是在一台 Mac 和受支持的客户端版本上观察到的，不保证适用于所有 UniVPN 版本或环境。此补丁只处理 `Handler route massage` 路由恢复路径；UniVPN 的其他路由管理路径不在其范围内。

工具目前只支持 `10781.19.0.1214`。它通过整个文件的 SHA-256 识别文件，校验补丁位置的预期字节，并确认补丁输出与记录的 SHA-256 一致。未知版本或已修改的文件会被拒绝。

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
- 这是非官方修改。UniVPN 更新可能替换已修改的客户端并使补丁失效，厂商也可能不支持修改后的客户端。
- 本仓库不包含 UniVPN 二进制文件、备份或安装器。
