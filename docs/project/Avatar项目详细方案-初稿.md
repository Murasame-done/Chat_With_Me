# 大学生服务外包创新创业大赛

## 作品设计文档

**作品名称：** 基于 LAM 与 RAG 的可定制数字人实时交互平台  
**作品选题：** 待补充  
**团队编号：** 待补充  
**团队名称：** 类人群星闪耀时
**电子邮箱：** 2606564552@qq.com

---

## 摘要

随着大模型、多模态生成和实时通信技术的发展，数字人系统已经从单一演示型应用逐步走向服务型、业务型和平台型应用。然而，当前大量数字人产品仍停留在“预设形象 + 通用问答 + 演示页面”的阶段，难以真正满足用户对个性化形象、知识增强回答、实时会话稳定性和工程可运维性的综合要求。尤其在实际落地过程中，常见问题集中表现为以下几个方面：其一，形象生成与运行链路割裂，上传图片后无法直接形成可被实时调用的数字人资产；其二，知识库配置、角色设定、对话服务和实时渲染服务缺乏统一管理，导致系统切换成本高、复用能力弱；其三，实时会话链路复杂，数字人在不同配置之间切换时容易出现配置错位、资源未就绪或状态不可见等问题；其四，远端部署与本地联调手段分散，开发、调试和运维过程依赖经验，难以支撑持续迭代。

基于上述问题，本项目设计并实现了一套面向业务场景的可定制数字人实时交互平台。平台以“数字人资产化、配置统一化、实时稳定化、部署规范化”为设计主线，围绕数字人的创建、管理、调用和维护构建完整工程闭环。系统在形象层支持“使用现有形象”和“上传图片生成自定义 LAM 形象”两类模式，并将生成结果统一存放在专门的 LAM 资产目录下供实时服务调用；在知识层将数字人配置与 Digital Human RAG 服务打通，使不同数字人能够绑定不同知识库和角色设定；在交互层通过 WebRTC 提供音视频实时会话能力，并补充 ASR、VAD、内容状态回传等调试观测信息；在工程层通过 AutoDL 远端部署脚本与本地联调脚本对服务启动、状态检查、配置切换、日志排查和隧道连接进行统一规范。

目前，项目已完成数字人管理原型、LAM 自定义形象接入、资产列表化管理、RTC 配置预切换、知识库绑定、实时会话联调、远端运维脚本规范化和代码快照回退机制等关键能力，已经具备继续向产品级平台演进的基础。未来，平台还可在音色资产化、任务中心、用户工作台重构以及心理状态异步分析等方向进一步拓展，使数字人从“可展示”逐步走向“可使用、可管理、可持续演进”。

**关键词：** 数字人；LAM；RAG；WebRTC；实时交互；资产管理；知识增强

---

## 目录

**第 1 章 作品概述**  
1.1 研究背景  
1.2 现有问题与需求分析  
1.3 项目目标  
1.4 作品简介  

**第 2 章 作品设计与实现**  
2.1 总体需求分析  
2.2 技术方案  
2.3 系统设计  
2.4 Web 端与交互实现  
2.5 远端部署与运维实现  

**第 3 章 创新性说明**  
3.1 LAM 形象资产化管理  
3.2 数字人配置与知识能力统一接入  
3.3 实时会话链路的预切换与可观测化  
3.4 运维脚本规范化与快照回退机制  

**第 4 章 测试分析**  
4.1 功能联调与链路验证  
4.2 当前问题与后续改进  

**第 5 章 总结与展望**  
5.1 项目成果总结  
5.2 应用价值与未来展望  

---

## 第 1 章 作品概述

### 1.1 研究背景

近年来，数字人逐渐成为人工智能应用中的重要方向。与传统聊天机器人相比，数字人不仅承担语言理解和内容生成任务，还承担身份呈现、实时交互、视觉表达和场景服务等多重职责，因此更接近真实业务中的“可感知服务入口”。在校园服务、企业咨询、品牌展示、教育陪伴、客服接待等场景中，用户对数字人的要求已经从“会回答问题”提升为“具备明确身份、可信形象、专业知识和稳定交互能力”。

从行业实践看，很多数字人系统虽然在模型能力或渲染效果上具备一定亮点，但仍普遍存在落地链路不完整的问题。一类系统强调形象展示，却缺少知识支撑和后台管理；另一类系统具备大模型对话能力，却难以与实时渲染和个性化形象生成协同工作；还有一些系统虽然支持本地调试，却在远端部署、服务切换和运维层面依赖大量人工操作，难以稳定推进。由此可见，数字人的核心问题并不只是“生成一个会说话的形象”，而是如何把形象、角色、知识、实时链路和工程运维组织成一套可长期维护的平台。

本项目正是在这一背景下展开。项目关注的不是单点模型效果，而是围绕“数字人如何真正被创建、被配置、被使用、被部署”的完整过程进行系统建设。换言之，本项目试图将实验性质的多模态能力转化为产品化、平台化的数字人方案。

### 1.2 现有问题与需求分析

结合前期调研与实际开发过程，当前数字人系统在工程落地中主要存在以下几类问题。

第一，个性化形象接入门槛较高。很多系统只能使用内置样例形象，缺少从用户上传图片到运行时资产的完整生成链路，即使能够离线生成，也无法被列表化管理，更无法在实时会话中稳定切换。

第二，数字人配置对象不统一。角色设定、知识库、音色、形象资产和实时配置通常分散在不同配置文件或不同服务中，缺乏统一对象模型。这样会直接导致一个数字人在创建后难以完整追踪其运行状态，也不利于后续维护和复用。

第三，实时链路切换复杂。数字人实时会话涉及管理端配置、RTC 实例配置、前端初始化配置、静态资源下载和数据通道通信等多个环节，任意一个环节状态不清晰，都可能造成用户进入实时页后空白、报错或加载错误形象。

第四，系统运维和联调成本高。当前很多项目仍依赖手工 SSH 登录、零散命令启动服务和口头记录的端口映射方式。随着服务数量增加，问题排查效率会显著下降，也不利于团队协作。

第五，前端交互缺少用户视角。调试期页面往往以接口验证和功能堆叠为主，普通用户难以理解数字人的创建流程、任务状态和会话使用路径。要让系统真正被使用，就必须从“功能页堆叠”转向“用户工作台”式结构。

### 1.3 项目目标

围绕上述问题，本项目提出以下建设目标。

1. 建立统一的数字人对象模型，使数字人具备可创建、可编辑、可查看、可删除、可运行的完整管理能力。
2. 建立形象资产化管理机制，支持用户选择现有形象或上传图片生成自定义 LAM 形象，并将资产统一纳入列表与状态体系。
3. 打通数字人与知识库、角色设定、实时 RTC 配置之间的关联关系，使数字人具备面向具体场景的专业交互能力。
4. 建立稳定的实时会话链路，支持数字人在进入实时页前完成配置切换和资源准备。
5. 建立规范化的本地联调与远端部署能力，降低日常维护和问题回溯成本。
6. 为后续音色克隆、任务中心、前端用户工作台与心理状态分析等功能预留结构性扩展空间。

### 1.4 作品简介

本项目是一套基于 LAM、RAG 和 WebRTC 构建的可定制数字人实时交互平台。用户可通过前端工作台创建数字人、配置角色信息、选择或生成形象、绑定知识库、选择音色并进入实时对话。系统后端负责数字人配置和资产状态管理，Digital Human RAG 负责知识增强对话与上下文处理，RTC 服务负责实时音视频链路和数字人渲染，AutoDL 运维层负责远端服务运行与本地联调支撑。

从整体定位上看，本项目并非单一的前端页面，也不是单一的对话接口，而是一套围绕数字人全生命周期组织起来的工程方案。它既关注用户可见的使用体验，也关注系统内部的资产组织、配置切换和运维流程。

---

## 第 2 章 作品设计与实现

### 2.1 总体需求分析

#### 2.1.1 用户角色与使用场景

本项目的直接使用者主要包括三类对象。

1. 运营或配置人员：负责创建数字人、编辑角色设定、上传形象和绑定知识库。
2. 终端使用者：负责进入数字人详情页或实时页，与数字人进行音视频互动。
3. 开发与运维人员：负责远端服务启动、日志排查、环境切换和链路联调。

基于这三类角色，系统需要同时满足“配置效率”“交互稳定”和“工程可维护”三种要求。换言之，平台既要让普通用户能理解数字人对象，也要让技术人员能控制底层链路状态。

#### 2.1.2 功能需求

系统功能需求主要包括以下几类。

1. 数字人管理需求：支持新增、编辑、删除、查看、启用和调试数字人。
2. 形象管理需求：支持内置形象选择、自定义图片上传、LAM 资产生成、状态查看和资产复用。
3. 声音管理需求：支持内置音色选择、参考音频上传以及后续音色资产化扩展。
4. 知识管理需求：支持数字人与知识库绑定，使不同数字人具备差异化回答能力。
5. 实时交互需求：支持设备授权、RTC 建连、渲染启动、语音会话和状态观测。
6. 运维支持需求：支持本地代理、远端重启、日志追踪、端口检查和配置切换。

#### 2.1.3 非功能需求

除功能之外，本项目还重点关注以下非功能需求。

1. 稳定性：在多次切换不同数字人后，实时页仍应能正确加载对应资产。
2. 可观测性：系统需要提供初始化状态、资产状态和实时通道状态，避免黑盒运行。
3. 可维护性：脚本、配置、接口和目录结构应当规范化，便于团队持续迭代。
4. 可扩展性：后续增加音色克隆、任务中心和用户工作台时，不应推翻当前结构。
5. 可回退性：在频繁联调和升级过程中，需要保留阶段性快照，降低回退成本。

### 2.2 技术方案

#### 2.2.1 总体架构

系统总体采用“前端工作台 + 管理后端 + 知识对话服务 + RTC 实时服务 + 资产与运维层”的分层架构。

1. 前端工作台负责数字人列表、创建页、详情页、文本调试页和实时页。
2. 管理后端负责数字人基础配置、资产管理、运行状态和接口编排。
3. Digital Human RAG 负责知识检索、上下文整合、角色化输出和会话状态维护。
4. OpenAvatarChat RTC 服务负责音视频流、数字人渲染、初始化配置与实时数据通道。
5. 资产层负责 LAM 生成结果、音色文件、头像图和运行时资源的组织与读取。
6. 运维层负责 AutoDL 上的服务部署、本地隧道映射和脚本化排障。

这一架构的核心价值在于把“用户配置”“知识对话”“实时渲染”和“部署管理”从松散集成转为统一组织，使数字人真正成为一个可以被管理的平台对象。

#### 2.2.2 形象技术方案

项目在形象层采用 LAM 作为可定制数字人形象方案。与传统仅支持预置资源的方式不同，本项目把形象定义为一种正式资产，并设计了两条入口：

1. 使用现有 LAM 资产。
2. 上传用户图片生成新的 LAM 资产。

在自定义图片生成路径中，系统会先保存源图文件，再创建对应的资产记录，随后调用 LAM 导出流程生成可被实时服务直接使用的资产包。生成完成后，资产会统一保存至专门目录，并在资产列表接口中返回。这样，生成结果不再是一次性的中间文件，而成为可复用、可选择、可追踪状态的正式资源。

此外，系统为形象资产建立了状态机逻辑。若资产仍处于生成中，关联数字人会在前端卡片上显示“初始化中”并禁止进入实时对话；只有在资产准备完成、配置切换成功之后，数字人才会恢复为可进入状态。这一设计减少了“空白页”“错误页”和“半初始化状态进入”的问题。

#### 2.2.3 知识对话技术方案

在知识能力上，项目通过 Digital Human RAG 将数字人与知识库系统打通。每个数字人都可以绑定对应的 `knowledge_base_id`，并结合角色设定、系统提示词和会话上下文进行回答生成。这样一来，数字人不再只是通用大模型前端，而是能够围绕具体领域进行更稳定的知识服务。

系统同时支持模板知识库与数字人专属知识库的组合使用方式。这意味着平台既可以快速复用通用知识模板，也能够针对某一角色逐步积累其专属知识资产。该方案为校园答疑数字人、业务客服数字人和品牌展示数字人等多种场景提供了能力基础。

#### 2.2.4 实时通信技术方案

在实时通信层，项目采用 WebRTC 作为主要音视频交互方案，并使用现有 RTC 服务承载数字人渲染与实时数据通道。与纯文本接口不同，实时数字人会话需要同时处理以下内容：

1. 浏览器设备权限申请与本地媒体流接入。
2. 远端数字人实例的配置切换与初始化。
3. 前端获取数字人初始化配置并加载对应形象资产。
4. 音视频链路建立与远端流回传。
5. 实时状态信息回传，包括 ASR、VAD、内容生成和通道状态。

因此，本项目在 RTC 进入前增加了 `rtc/prepare` 预切换机制，用于先完成数字人配置切换，再允许用户进入实时会话。该机制解决了“当前页面进入的是 A 数字人，但 RTC 实例仍加载 B 数字人配置”的错位问题。

#### 2.2.5 运维与联调技术方案

考虑到项目服务运行在 AutoDL 远端环境，而前端日常联调发生在本地浏览器中，项目设计了“远端服务 + 本地代理”联调方案。远端运行管理后端、RAG 服务、RTC 服务和 TURN 服务，本地通过 SSH 隧道映射到统一访问地址，再由前端开发服务代理请求。

在此基础上，项目将运维脚本统一收口至 `ops/` 目录，包括远端服务重启、停止、状态查看、日志跟踪、远端脚本同步、本地联调启动与关闭等入口。相较于早期零散脚本和临时命令，当前方案更适合长期迭代与协作维护。

### 2.3 系统设计

#### 2.3.1 数字人对象模型设计

本项目将数字人抽象为一个统一对象，而不是多个松散配置项的集合。一个数字人对象通常至少包含以下内容：

1. 基础身份信息，如名称、角色描述、欢迎语等。
2. 形象配置，包括头像、LAM 资产选择方式和当前运行形象。
3. 声音配置，包括内置音色或参考音频元数据。
4. 知识配置，包括模板知识库和专属知识库绑定。
5. 实时运行配置，包括 RTC 进入状态、是否可用和最近准备结果。

通过统一对象模型，系统能够把“编辑配置”和“进入运行”联系起来，避免不同模块之间状态割裂。

#### 2.3.2 形象资产目录与调用设计

为了让自定义形象真正可被实时页调用，项目专门为 LAM 资产设计了目录与调用策略。所有生成资产都归档到统一目录下，并以资产 ID 作为组织单位。资产准备完成后会被打包为可下载的运行时资源，供 RTC 初始化配置直接引用。这样一来，前端实时页只需要根据初始化接口返回的资源地址加载资产，而不需要关心导出脚本、临时文件和后台路径细节。

这种设计的好处主要有三点：

1. 资产归档清晰，便于复用和维护。
2. 运行时只依赖稳定资产路径，不依赖临时中间目录。
3. 资产能够与数字人对象解耦，一个形象可以被多个数字人复用。

#### 2.3.3 实时页状态设计

实时页本质上不是一个单纯的播放页，而是一个包含“准备、授权、建连、展示、状态观测”的复杂交互页。因此，系统将实时页状态划分为多个阶段：

1. 会话准备阶段：完成当前数字人的 RTC 配置切换。
2. 初始化阶段：读取初始化配置并定位形象资源。
3. 权限阶段：请求麦克风、摄像头等设备权限。
4. 会话运行阶段：建立 RTC 连接并开始音视频交互。
5. 状态观测阶段：实时展示 ASR、VAD、文本状态和通道信息。

通过显式状态设计，用户可以更清楚地理解实时会话当前处于哪个阶段，开发者也更容易排查具体问题发生在哪一层。

#### 2.3.4 前端结构设计

当前前端已完成数字人列表、创建页、详情页、文本调试页和实时页的原型化打通。列表页用于查看数字人及其可用状态，创建页用于配置数字人基础信息和形象来源，详情页用于综合展示数字人信息与进入调试入口，文本调试页用于验证知识对话与角色设定效果，实时页用于验证渲染、音视频链路和调试状态。

虽然当前前端仍带有联调阶段特征，但其结构已经覆盖了数字人平台所需的主要用户路径，也为后续重构为“用户工作台”奠定了基础。

#### 2.3.5 后端接口设计

后端围绕数字人对象提供基础 CRUD 接口、配置读取接口、LAM 资产列表接口、实时准备接口与运行状态接口。通过这些接口，前端能够完成数字人创建、资产选择、状态读取和 RTC 进入前的准备动作。

从设计上看，这一层承担的是“配置中枢”角色。一方面，它要组织前端所需的数据结构；另一方面，它要把数字人配置向下转换为 RTC 服务与 RAG 服务可识别的运行信息。

#### 2.3.6 代码级架构拆解

为了更准确地说明本项目的实际工程结构，下面从代码目录、核心数据对象和关键调用链三个层面，对系统进行代码级说明。这里强调的不是概念层架构，而是当前仓库中已经实现的真实链路。

#### 2.3.6.1 代码目录分层

当前项目可以概括为五个主要代码层。

1. 管理前端层：`ChatAvatar/src/handlers/client/rtc_client/frontend/src`
   这一层负责数字人列表、创建页、详情页、文本调试页和实时页，是用户直接交互的入口。
2. 管理后端层：`OpenAvatarChat/backend`
   这一层负责数字人对象、LAM 资产、音色元数据、配置文件生成和 RTC 预切换接口。
3. 运行时 RTC 与渲染层：`OpenAvatarChat/src`
   这一层负责 WebRTC 会话、实时媒体流、LAM 资源下发、数据通道消息和运行时 handler 装配。
4. 知识与对话层：`OpenAvatarChat/Digital_human_RAG/backend/app`
   这一层负责会话创建、turn 处理、RAG 检索、心理状态估计、输出生成与写回。
5. 运维与联调层：`ops/local` 与 `ops/remote`
   这一层负责本地联调入口、SSH 隧道、远端服务重启、RTC 启动和环境规范化。

从代码组织方式上看，本项目不是把所有逻辑堆在同一服务里，而是明确区分了“配置管理”“运行时会话”“知识服务”和“运维联调”四类职责。

#### 2.3.6.2 核心持久化对象与落盘位置

项目当前的核心数据并不依赖单一数据库，而是由若干目录和 JSON/YAML 文件共同承载。

1. 数字人对象信息：`OpenAvatarChat/avatars/{avatar_id}.json`
   用于保存数字人的基础信息、知识绑定、LAM 选择结果、创建时间和配置文件路径。
2. RTC 运行配置：`OpenAvatarChat/config/avatar_{avatar_id}.yaml`
   用于保存该数字人对应的 OpenAvatarChat 运行时 handler 配置，是 RTC 切换的核心依据。
3. LAM 生成资产元数据：`OpenAvatarChat/lam_assets/generated/{asset_id}/metadata.json`
   用于保存 LAM 资产状态、zip 路径、预览图和错误信息。
4. LAM 运行时资源包：`OpenAvatarChat/lam_assets/generated/{asset_id}/{asset_id}.zip`
   用于供 RTC 侧的 LAM 客户端直接下载和渲染。
5. 上传头像临时区：`OpenAvatarChat/temp_avatar_images`
   用于保存用户上传但尚未纳入 LAM 资产体系的源图片。
6. 音色临时文件与元数据：`OpenAvatarChat/temp_voice_samples`、`OpenAvatarChat/voices`
   用于保存上传音频和其运行时前置元数据。

这种设计意味着：项目当前的“数字人平台对象”并不是抽象概念，而是由 `avatar json + rtc yaml + lam asset metadata + knowledge binding` 四部分共同组成。

#### 2.3.6.3 数字人创建链路

数字人创建链路从前端表单开始，最终落到数字人 JSON、RTC YAML 和可选的知识库对象上。实际代码链路如下：

```text
AvatarFormPage.vue
-> prototype/api.ts createAvatar()
-> POST /api/avatars/
-> backend/api/avatar.py create_avatar()
-> AvatarManager.create_avatar()
-> AvatarManager._apply_lam_settings()
-> AvatarManager._register_avatar_to_rag() [persistent 模式]
-> AvatarManager._generate_avatar_config()
-> 写入 avatars/{avatar_id}.json
-> 写入 config/avatar_{avatar_id}.yaml
```

这条链路中，前端创建入口位于 `AvatarFormPage.vue`。页面中通过 `form.avatar_source_mode` 区分“现有形象”与“自定义形象”，并通过 `submit()` 调用 `prototype/api.ts` 中的 `createAvatar()`。该函数会将表单和图片拼成 `FormData` 并发送到管理后端。

后端入口位于 `OpenAvatarChat/backend/api/avatar.py`。其中 `_parse_avatar_payload()` 负责解析 JSON 或表单数据；如果表单里包含 `avatar_image` 文件，则 `_save_avatar_image()` 会先将文件保存到 `temp_avatar_images`，再把可访问 URL 写回 payload。

之后，请求进入 `OpenAvatarChat/backend/services/avatar_manager.py` 的 `create_avatar()`。这一步会做四件关键事情：

1. 生成 `avatar_id`，构建数字人基础对象。
2. 调用 `_apply_lam_settings()`，决定当前数字人的形象来源和 `selected_lam_asset_id`。
3. 若 `session_type == persistent`，调用 `_register_avatar_to_rag()` 为数字人申请知识库。
4. 调用 `_generate_avatar_config()` 生成 RTC 运行配置 YAML。

也就是说，数字人创建并不是只保存一条记录，而是同时完成了“对象保存”“可选知识库注册”“运行时配置生成”三个动作。

#### 2.3.6.4 自定义 LAM 形象生成链路

自定义形象是本项目最重要的代码链之一。其真实链路如下：

```text
AvatarFormPage.vue 选择 avatar_source_mode=custom
-> createAvatar/updateAvatar 上传 avatar_image
-> backend/api/avatar.py _save_avatar_image()
-> AvatarManager._apply_lam_settings()
-> lam_asset_library.upsert_generated_asset()
-> lam_assets/source_images/{asset_id}.*
-> metadata.json status=initializing
-> _start_generation()
-> _run_generation()
-> 调用 LAM_EXPORT_COMMAND_TEMPLATE 或 fallback zip
-> 生成 {asset_id}.zip
-> metadata.json status=ready
-> AvatarManager.get_avatar() / get_all_avatars()
-> AvatarResponse.selected_lam_asset_status / realtime_available
```

在代码上，自定义形象的核心不是表单，而是 `AvatarManager._apply_lam_settings()` 和 `LamAssetLibrary.upsert_generated_asset()` 这两个环节。

`_apply_lam_settings()` 会先判断当前基础配置的渲染模型是否为 `LAM`。只有在 `render_model == "LAM"` 时，才会继续处理 `avatar_source_mode`。若模式为 `custom`，该函数会：

1. 从 `avatar_image_url` 反查本地源图路径。
2. 生成或复用 `asset_id`，默认命名为 `lam_{avatar_id}`。
3. 调用 `lam_asset_library.upsert_generated_asset()` 建立或刷新资产。
4. 把 `selected_lam_asset_id` 写回数字人对象。
5. 把预览图 URL 写回 `avatar_image_url`。

`lam_asset_library.py` 则负责真正的资产管理。它会把上传图片拷贝到 `lam_assets/source_images`，同时在 `lam_assets/generated/{asset_id}` 下创建元数据，并把状态先标成 `initializing`。随后 `_start_generation()` 会起后台线程，调用 `_run_generation()` 执行导出命令或 fallback 逻辑。

生成成功后，`metadata.json` 会变成 `status=ready`，并生成 `{asset_id}.zip` 作为运行时资源包；若失败，则会写入 `error_message`。前端数字人列表页和详情页依赖的“初始化中 / 可用 / 不可用”状态，实际就是通过 `AvatarManager._build_avatar_response()` 读取该资产状态后计算出来的。

#### 2.3.6.5 数字人与知识库绑定链路

数字人与知识库的绑定并不是在前端临时拼接，而是在创建或更新时由管理后端主动向 RAG 服务注册。代码链路如下：

```text
AvatarManager.create_avatar() / update_avatar()
-> _register_avatar_to_rag()
-> POST Digital Human RAG /knowledge/bases
-> 返回 base_id
-> _import_initial_knowledge()
-> POST /knowledge/bases/{base_id}/documents
-> avatar_info["knowledge_base_id"] 持久化
-> _generate_avatar_config(... knowledge_base_id ...)
```

具体来说，`AvatarManager._register_avatar_to_rag()` 会向 RAG 服务发送一个 `knowledge/bases` 请求，payload 中包含：

1. `name`：数字人专属知识库名称。
2. `namespace`：直接使用 `avatar_id`。
3. `knowledge_type`：当前固定为 `avatar_knowledge`。
4. `tags`：标记为 `avatar`、`knowledge`、`personalized`。

若创建成功，后端会得到 `base_id`，并继续调用 `_import_initial_knowledge()`，把 `persona` 与 `initial_knowledge` 写成文档导入到该知识库中。这样一来，数字人的人设和初始资料并不是停留在前端字段，而会变成真正可被检索和会话使用的知识内容。

#### 2.3.6.6 RTC 运行配置生成链路

数字人真正能否进入实时会话，不取决于列表页状态，而取决于是否生成了正确的 RTC YAML 配置。代码链路如下：

```text
AvatarManager._generate_avatar_config()
-> _get_avatar_handler()
-> _get_tts_handler()
-> _get_llm_handler()
-> handler_configs 写入 YAML
-> config/avatar_{avatar_id}.yaml
```

`_generate_avatar_config()` 的职责是把“数字人对象”翻译成“OpenAvatarChat 运行配置”。这一步会装配出以下 handler 组合：

1. `RtcClient`：负责前端 WebRTC 客户端接入。
2. `SileroVad`：负责 VAD。
3. `SenseVoice`：负责 ASR。
4. `CosyVoice` 或 `Edge_TTS`：负责 TTS。
5. `DigitalHumanRAG` 或其他 LLM handler：负责内容生成。
6. `LamClient` / `LAM_Driver` 或 `LiteAvatar` / `AvatarMusetalk`：负责数字人渲染侧。

其中最关键的是 `_get_avatar_handler()`。如果当前 `render_model == "LAM"`，它会把 `lam_asset_library.get_asset()` 返回的 `asset_path` 写进 `LamClient` 的 `asset_path` 字段。也就是说，LAM 资产最终之所以能在 RTC 中被使用，是因为它被编排进了数字人专属 YAML，而不是在前端硬编码。

#### 2.3.6.7 RTC 配置切换与初始化链路

项目当前把“RTC 运行实例切换”和“前端读取当前 RTC 配置”拆成了两个环节。

第一层是管理后端的 `prepare_rtc()`：

```text
POST /api/avatars/{avatar_id}/rtc/prepare
-> AvatarManager.prepare_rtc()
-> _resolve_rtc_prepare_command()
-> 执行远端 RTC 切换脚本
-> 返回 ready / initializing / error
```

`prepare_rtc()` 会先检查当前数字人的 `realtime_available`。如果对应 LAM 资产还在初始化，就直接返回不可用；如果可用，则根据环境变量和脚本约定找到 RTC 切换命令，切换当前 8282 实例正在使用的 YAML 配置。

第二层是 RTC 服务本身的初始化配置输出：

```text
client_handler_rtc.py setup_rtc_ui()
-> fastapi.state.openavatarchat_avatar_config
-> fastapi.state.openavatarchat_client_rtc_configuration
-> GET /openavatarchat/initconfig
-> 返回 avatar_config + rtc_configuration
```

在 `OpenAvatarChat/src/handlers/client/rtc_client/client_handler_rtc.py` 中，`setup_rtc_ui()` 会把当前 avatar 配置和 RTC 配置写入 `fastapi.state`，并统一提供 `/openavatarchat/initconfig` 接口。这样一来，前端不需要直接读取 YAML 文件，只需要请求这个接口即可得到当前 RTC 实例实际挂载的配置。

需要说明的是，当前恢复到稳定基线后的前端实时页，主要通过读取 `/openavatarchat/initconfig` 来拿当前 RTC 实例的有效配置；而 `prepare_rtc()` 这一接口则更多用于进入实时页前的显式切换、脚本化准备或联调阶段的预热控制。也就是说，这两个接口在当前项目中是互补关系，而不是互相替代关系。

如果当前是 LAM 模式，则 `client_handler_lam.py` 还会进一步把下列信息写入 `avatar_config`：

1. `avatar_type = "lam"`
2. `avatar_ws_route = "/ws/lam_data_stream"`
3. `avatar_assets_path = "/download/lam_asset/{file_name}"`

这就是前端实时页最终能知道“我现在该加载哪个 zip、连哪个 websocket”的来源。

#### 2.3.6.8 前端实时会话链路

前端实时会话不是一个单独的 fetch 请求，而是一整条页面与 store 协作链。当前代码链路如下：

```text
AvatarListPage.vue / AvatarDetailPage.vue
-> navigate(`/avatars/{id}/chat`)
-> AvatarChatPage.vue loadPage()
-> getAvatar()
-> getManagementHealth()
-> getRagReadyHealth()
-> getRtcInitConfig()
-> useVideoChatStore 写入 rtcConfig / avatarType / avatarWSRoute / avatarAssetsPath
-> WebcamPermission.vue accessDevice()
-> store.accessDevice() / fillStream()
-> store.startWebRTC()
-> setupWebRTC(...)
-> 建立 peerConnection + dataChannel
-> 若 avatarType=lam，则初始化 gaussian 渲染
```

这里有两个关键点。

第一，`AvatarChatPage.vue` 本身并不承担底层 WebRTC 细节，它主要负责读取数字人信息、读取 `/openavatarchat/initconfig` 并把这些配置灌入 Pinia store。

第二，真正的 RTC 建连逻辑在 `frontend/src/store/index.ts` 中。`accessDevice()` 负责设备权限和本地流准备，`fillStream()` 负责本地轨道补齐与设备信息更新，`startWebRTC()` 负责创建 `RTCPeerConnection`、绑定远端视频、初始化 data channel，并在 `avatarType == 'lam'` 时启动本地 LAM 渲染器。

因此，实时页在前端并不是“一个组件完成一切”，而是“页面负责业务上下文，store 负责连接状态机，VideoChat 负责渲染与交互”三层分工。

#### 2.3.6.9 RTC 数据通道与 ASR/VAD/内容状态链路

用户在实时页看到的 ASR、VAD 和内容状态，不是前端推断出来的，而是由 RTC 服务通过 data channel 主动回传。代码链路如下：

```text
用户语音 / 文本
-> RtcStream.receive() / video_receive() / data channel message
-> RtcClientSessionDelegate.put_data()
-> ChatEngine handlers (VAD / ASR / LLM / Avatar)
-> RtcStream.process_chat_history()
-> data channel 回传 chat / status / avatar_end
-> VideoChat/index.vue 监听 message
-> store.handleRtcStatus()
-> AvatarChatPage.vue 展示 ASR / VAD / 内容 / 时间线
```

在 `OpenAvatarChat/src/service/rtc_service/rtc_stream.py` 中，`RtcStream` 负责三类动作：

1. `receive()` 和 `video_receive()`：接收浏览器来的音频和视频帧，并交给 `RtcClientSessionDelegate.put_data()`。
2. `set_channel()`：接管 data channel，既监听前端发来的 `chat` 与 `stop_chat`，也负责把服务端处理后的文本与状态回传给前端。
3. `process_chat_history()`：把处理后的 `HUMAN_TEXT` 和 `AVATAR_TEXT` 组织成 `chat` 消息与 `status` 消息。

回传给前端的状态包括：

1. `client_text_submitted`
2. `human_text_ready`
3. `avatar_text_started`
4. `avatar_text_chunk`
5. `avatar_text_end`
6. `busy`
7. `interrupt_requested`

前端 `VideoChat/index.vue` 监听这些消息后，会把它们交给 `store.handleRtcStatus()`，再由 `AvatarChatPage.vue` 统一展示为 ASR 文本、VAD/通道状态、内容生成结果、最近错误和状态时间线。也正因为这条链存在，当前实时页不仅能“说”和“看”，还具备较强的调试可观测性。

#### 2.3.6.10 Digital Human RAG 会话处理链路

知识问答与心理状态分析链路集中在 `Digital_human_RAG/backend/app` 下。实际处理顺序如下：

```text
LLM handler / 文本调试页
-> POST /api/sessions
-> POST /api/sessions/{session_id}/turns
-> routes_sessions.py create_turn()
-> container.graph.invoke(graph_input)
-> builder.py build_graph()
-> load_context
-> perception_stub
-> fusion_node
-> reassessment_node
-> retrieval_node
-> decision_output_a
-> decision_output_b
-> safety_node
-> writeback_node
```

`routes_sessions.py` 是 RAG 的统一 turn 入口。它先拼出 `graph_input`，再调用 `container.graph.invoke()` 执行整条图。图结构在 `graph/builder.py` 中定义，当前是串行顺序图。

各节点职责如下：

1. `load_context`：加载 session 历史、长期记忆和 profile。
2. `perception_stub`：把文本、音频、视频输入整理成统一 observation。
3. `fusion_node`：把多模态线索融合成 `current_psych_state`。
4. `reassessment_node`：计算相对上一轮的状态变化。
5. `retrieval_node`：走检索编排器查询上下文。
6. `decision_output_a`：生成给用户看的主回复。
7. `decision_output_b`：生成内部状态更新、记忆更新和下一步计划。
8. `safety_node`：在高风险场景下改写输出并补充升级建议。
9. `writeback_node`：把 `output_b` 写回 memory store 和 Milvus。

其中，真正调用模型的是 `services/deepseek_client.py`。该文件通过 `generate_output_a()` 和 `generate_output_b()` 生成两类结构化 JSON 输出，并在必要时执行 JSON 修复与 schema 校验。换句话说，当前 RAG 不是直接返回一句文本，而是返回一组结构化决策结果，然后由上层决定如何展示与落库。

#### 2.3.6.11 运行时 LLM handler 对接链路

在 OpenAvatarChat 运行时，数字人并不是直接调用 RAG 路由文件，而是通过 LLM handler 接入。当前数字人配置在 `_get_llm_handler()` 中会把 `DigitalHumanRAG` handler 写入 YAML，核心模块是：

`OpenAvatarChat/src/handlers/llm/digital_human_rag/llm_handler_digital_human_rag.py`

这层 handler 负责把 OpenAvatarChat 的会话输入翻译成 RAG 服务能理解的 session 请求。它会：

1. 创建 session。
2. 把当前文本发送到 `/api/sessions/{session_id}/turns`。
3. 从响应中尝试提取回复文本。
4. 结束 session。

也就是说，管理后端负责“数字人配置 -> YAML”，而运行时 handler 负责“YAML 中的 DigitalHumanRAG 配置 -> RAG HTTP 请求”。这两层共同构成了数字人与知识服务的最终联通。

#### 2.3.6.12 本地联调与远端运维链路

项目的运维部分同样具备明确的代码链。

本地联调入口：

```text
ops/local/start-local-debug.ps1
-> 建立 SSH 隧道
-> 映射 18000 -> 8000
-> 映射 19000 -> 9000
-> 映射 8282 -> 8282
-> 映射 TURN 端口
-> 启动本地 Vite 前端
-> 等待 frontend / management / rag / rtc 四个入口健康
```

远端重启入口：

```text
ops/remote/restart-services.sh
-> stop_all_services
-> ensure_redis
-> configure_lam_export
-> start_backend_service
-> start_rag_service
-> start-rtc.sh {rtc_config}
-> print_service_summary
```

这意味着平时联调时，本地开发者面对的并不是一组零散命令，而是一整套“本地脚本拉起隧道 + 远端脚本启动服务 + 管理后端切换 RTC 配置 + 前端读取 initconfig”的稳定流程。对本项目来说，这部分并非附属工作，而是支撑整个数字人链路长期可用的重要工程基础。

#### 2.3.6.13 系统整体架构图（文字版）

为了便于从全局理解当前项目，下面给出系统整体架构图的文字版。该图不是抽象想象图，而是按当前仓库和部署方式整理得到。

```text
[浏览器用户]
    |
    v
[Vue 前端工作台 / 5173]
    |
    |-- 数字人管理接口 ----------------------------.
    |                                             |
    v                                             |
[管理后端 / 8000]                                |
    |                                             |
    |-- Avatar API                               |
    |-- LAM Asset API                            |
    |-- Voice API                                |
    |-- AvatarManager                            |
    |      |                                     |
    |      |-- avatars/{id}.json                 |
    |      |-- config/avatar_{id}.yaml           |
    |      |-- lam_assets/generated/...          |
    |      `-- voices/*.json                     |
    |                                             |
    |-- 调用 Digital Human RAG -------------------'
    |
    |-- RTC 预切换脚本
    v
[RTC 服务 / 8282]
    |
    |-- /openavatarchat/initconfig
    |-- /download/lam_asset/{zip}
    |-- /ws/lam_data_stream/{rtc_id}
    |-- WebRTC Stream + DataChannel
    |
    |-- 根据 avatar_{id}.yaml 装配 handler:
    |      RtcClient / VAD / ASR / TTS / LLM / Avatar
    v
[数字人实时音视频会话]

[Digital Human RAG / 9000]
    |
    |-- /api/sessions
    |-- /api/sessions/{id}/turns
    |-- /api/sessions/{id}/end
    |-- graph.invoke()
    |-- output_a / output_b / writeback
    v
[记忆存储 / 检索 / 长期上下文]
```

如果按“开发联调环境”再拆一层，当前本地与远端关系如下：

```text
[本地 Windows]
    |
    |-- ops/local/start-local-debug.ps1
    |      |-- 启动 ssh 隧道
    |      |-- 启动 Vite
    |      `-- 健康检查
    |
    |-- 127.0.0.1:5173  -> 前端
    |-- 127.0.0.1:18000 -> 远端 8000
    |-- 127.0.0.1:19000 -> 远端 9000
    |-- 127.0.0.1:8282  -> 远端 8282
    `-- 127.0.0.1:3478  -> 远端 TURN

[AutoDL 远端]
    |
    |-- ops/remote/restart-services.sh
    |-- 管理后端
    |-- RAG 服务
    |-- RTC 服务
    `-- TURN 服务
```

#### 2.3.6.14 核心时序图（文字版）

下面把最关键的几条时序链进一步拆开，便于后续写报告时直接转成流程图。

##### 2.3.6.14.1 数字人创建时序

```text
用户
-> AvatarFormPage.vue 填写表单
-> prototype/api.ts createAvatar()
-> POST /api/avatars/
-> avatar.py create_avatar()
-> AvatarManager.create_avatar()
-> _apply_lam_settings()
-> [可选] _register_avatar_to_rag()
-> _generate_avatar_config()
-> 写 avatar json
-> 写 rtc yaml
-> 返回 AvatarResponse
-> 前端跳转详情页
```

##### 2.3.6.14.2 自定义 LAM 生成时序

```text
用户
-> AvatarFormPage.vue 选择“2，自定义形象”
-> 上传 avatar_image
-> avatar.py _save_avatar_image()
-> AvatarManager._apply_lam_settings()
-> lam_asset_library.upsert_generated_asset()
-> 复制源图到 lam_assets/source_images
-> 生成 metadata.json(status=initializing)
-> 后台线程 _run_generation()
-> 调用 LAM 导出命令
-> 输出 asset zip
-> metadata.json(status=ready)
-> get_avatar()/get_all_avatars()
-> 前端列表显示“初始化中 -> 可用”
```

##### 2.3.6.14.3 进入实时会话时序

```text
用户
-> AvatarListPage.vue / AvatarDetailPage.vue 点击“实时会话”
-> 跳转 AvatarChatPage.vue
-> loadPage()
-> getAvatar()
-> getManagementHealth()
-> getRagReadyHealth()
-> getRtcInitConfig()
-> store 写入 rtcConfig / avatarType / avatarAssetsPath
-> 用户点击 WebcamPermission
-> accessDevice()
-> fillStream()
-> startWebRTC()
-> 建立 peerConnection / dataChannel
-> [若 LAM] 建立 ws/lam_data_stream
-> 下载 /download/lam_asset/{zip}
-> 舞台开始显示数字人
```

##### 2.3.6.14.4 一轮实时语音会话时序

```text
用户说话
-> 浏览器本地麦克风轨
-> RtcStream.receive()
-> RtcClientSessionDelegate.put_data(AUDIO)
-> SileroVad 判断起止
-> SenseVoice 产出 HUMAN_TEXT
-> RtcStream 通过 data channel 回传 human_text_ready
-> LLM handler 调用 DigitalHumanRAG
-> RAG graph 生成 output_a / output_b
-> TTS 生成音频
-> Avatar handler 生成动作 / 视频
-> RtcStream 回传 avatar_text_started / avatar_text_chunk / avatar_text_end
-> 浏览器更新字幕、状态、舞台音视频
```

##### 2.3.6.14.5 文本调试与 RAG 会话时序

```text
用户在文本调试页输入问题
-> 前端调用 RAG session API
-> /api/sessions 创建会话
-> /api/sessions/{id}/turns 提交 turn
-> routes_sessions.py create_turn()
-> graph.invoke()
-> load_context -> perception -> fusion -> retrieval
-> generate_output_a()
-> generate_output_b()
-> writeback_node()
-> 返回 payload.output_a / payload.output_b
-> 前端展示主回答与调试信息
```

#### 2.3.6.15 核心模块职责矩阵

下面给出更适合报告展示的模块职责矩阵。

| 层级 | 模块 | 关键文件 | 主要职责 | 关键输入 | 关键输出 |
|---|---|---|---|---|---|
| 前端 | 数字人列表页 | `AvatarListPage.vue` | 展示数字人卡片、状态和实时入口 | `AvatarResponse[]` | 跳转详情页/实时页 |
| 前端 | 数字人表单页 | `AvatarFormPage.vue` | 创建或编辑数字人、上传头像和音频 | `AvatarPayload`、图片文件、音频文件 | `createAvatar/updateAvatar` 请求 |
| 前端 | 实时页 | `AvatarChatPage.vue` | 读取数字人状态、拉取 initconfig、承接实时舞台 | `avatarId`、`RtcInitConfigResponse` | WebRTC 初始化上下文 |
| 前端 | RTC store | `store/index.ts` | 管理设备、连接状态机、字幕和调试状态 | `rtcConfig`、本地流、data channel | `streamState`、状态时间线 |
| 后端 | Avatar API | `backend/api/avatar.py` | 解析表单、创建/更新数字人、RTC prepare | JSON/FormData | `AvatarResponse`、`RtcPrepareResponse` |
| 后端 | AvatarManager | `backend/services/avatar_manager.py` | 数字人对象总控、生成 YAML、绑定知识库 | `AvatarCreate/Update` | avatar json、config yaml |
| 后端 | LAM 资产库 | `backend/services/lam_asset_library.py` | 管理 LAM 资产、执行导出、维护状态 | `asset_id`、源图路径 | metadata.json、asset zip |
| 后端 | Voice 资产库 | `backend/services/voice_library.py` | 管理上传音频和运行时前置元数据 | 音频文件、base_config | `voice_*.json` |
| RTC | RTC Client Handler | `client_handler_rtc.py` | 挂载 WebRTC UI、输出 initconfig | YAML 中的 handler 配置 | `/openavatarchat/initconfig` |
| RTC | LAM Client Handler | `client_handler_lam.py` | 暴露 LAM 下载路由和动作 websocket | `asset_path` | `avatar_assets_path`、`avatar_ws_route` |
| RTC | RtcStream | `rtc_stream.py` | 接音视频、转发 data channel、回传状态 | 浏览器流、TEXT/AUDIO/VIDEO | `chat/status/avatar_end` |
| RAG | Session API | `routes_sessions.py` | 创建 session、处理 turn、结束 session | session/turn envelope | `output_a`、`output_b` |
| RAG | Graph Builder | `builder.py` | 组装 RAG 处理图 | `GraphDependencies` | 顺序执行图 |
| RAG | Graph Nodes | `nodes.py` | 感知、融合、检索、生成、写回 | `GraphState` | 更新后的 `GraphState` |
| RAG | DeepSeek Client | `deepseek_client.py` | 生成结构化 output_a/output_b | graph_input | schema 合法的 JSON 输出 |
| 运维 | 本地联调脚本 | `ops/local/start-local-debug.ps1` | 建立隧道、启动 Vite、健康检查 | SSH 参数、端口配置 | 本地联调入口 |
| 运维 | 远端重启脚本 | `ops/remote/restart-services.sh` | 重启 backend/rag/rtc/turn | rtc config 路径 | 远端服务可用状态 |

#### 2.3.6.16 管理后端接口表

下面列出当前数字人平台管理侧最核心的 HTTP 接口。

| 接口 | 方法 | 主要调用方 | 关键请求字段 | 关键响应字段 | 核心实现文件 |
|---|---|---|---|---|---|
| `/api/avatars/` | `POST` | `AvatarFormPage.vue` | `name`、`persona`、`session_type`、`base_config`、`tts_voice`、`avatar_source_mode`、`selected_lam_asset_id`、`avatar_image` | `AvatarResponse` | `backend/api/avatar.py` |
| `/api/avatars/` | `GET` | 列表页 | 无 | `AvatarResponse[]` | `backend/api/avatar.py` |
| `/api/avatars/{avatar_id}` | `GET` | 详情页、实时页 | `avatar_id` | `AvatarResponse` | `backend/api/avatar.py` |
| `/api/avatars/{avatar_id}` | `PUT` | 编辑页 | 同创建接口，支持局部更新 | `AvatarResponse` | `backend/api/avatar.py` |
| `/api/avatars/{avatar_id}` | `DELETE` | 列表页 | `avatar_id` | 删除结果 | `backend/api/avatar.py` |
| `/api/avatars/configs/base` | `GET` | 创建页 | 无 | `BaseConfigResponse[]` | `backend/api/avatar.py` |
| `/api/avatars/{avatar_id}/rtc/prepare` | `POST` | 联调工具、实时页前置准备 | `avatar_id` | `RtcPrepareResponse` | `backend/api/avatar.py` |
| `/api/lam/assets` | `GET` | 创建页 | 无 | `LamAssetResponse[]` | `backend/api/lam.py` |
| `/api/voices/` | `GET` | 创建页 | `base_config`、`tts_model` | 内置音色和上传音色目录 | `backend/api/voice.py` |
| `/api/voices/upload` | `POST` | 创建页 | `voice_file`、`display_name`、`reference_text` | 上传音色元数据 | `backend/api/voice.py` |

#### 2.3.6.17 管理后端关键对象字段表

##### 2.3.6.17.1 AvatarResponse 字段

| 字段 | 含义 | 生产位置 | 消费位置 |
|---|---|---|---|
| `id` | 数字人唯一 ID | `AvatarManager.create_avatar()` | 列表页、详情页、实时页 |
| `name` | 数字人名称 | 表单输入 | 所有展示页 |
| `persona` | 角色设定 / 系统人设 | 表单输入 | 详情页、RAG 配置 |
| `session_type` | 临时或持久会话模式 | 表单输入 | 后端创建知识库逻辑 |
| `base_config` | 运行配置模板 | 表单输入 | `_resolve_base_config_info()` |
| `tts_voice` | 当前音色 ID | 表单输入 | `_get_tts_handler()` |
| `knowledge_base_id` | 专属知识库 ID | `_register_avatar_to_rag()` | 详情页、RAG handler |
| `template_base_id` | 模板知识库 ID | 表单输入/前端推荐 | 文本调试与知识调试 |
| `avatar_source_mode` | `existing` 或 `custom` | 表单输入、`_apply_lam_settings()` | 创建页、列表页 |
| `selected_lam_asset_id` | 当前选中的 LAM 资产 ID | `_apply_lam_settings()` | RTC YAML、列表页 |
| `selected_lam_asset_status` | LAM 资产状态 | `_build_avatar_response()` | 列表页、详情页 |
| `realtime_status` | 当前实时状态 | `_build_avatar_response()` | 列表页、详情页 |
| `realtime_available` | 是否允许进入实时页 | `_build_avatar_response()` | 实时入口按钮 |

##### 2.3.6.17.2 LamAssetResponse 字段

| 字段 | 含义 | 生产位置 | 消费位置 |
|---|---|---|---|
| `id` | 资产 ID | `lam_asset_library` | 创建页、AvatarManager |
| `name` | 资产显示名 | `upsert_generated_asset()` | 创建页 |
| `source_type` | `builtin` 或 `generated` | `lam_asset_library` | 创建页、详情页 |
| `status` | `initializing/ready/failed` | `_run_generation()` | 列表页、详情页 |
| `asset_path` | 资产 zip 真实路径 | `lam_asset_library` | `_get_avatar_handler()` |
| `preview_image_url` | 预览图 URL | `lam_asset_library` | 创建页、列表页 |
| `error_message` | 生成失败原因 | `_run_generation()` | 详情页、后续任务中心 |

##### 2.3.6.17.3 RtcPrepareResponse 字段

| 字段 | 含义 | 用途 |
|---|---|---|
| `avatar_id` | 当前准备的数字人 ID | 前端或脚本确认对象 |
| `status` | `ready / initializing / error` | 判断 RTC 是否可切换 |
| `message` | 人类可读说明 | 页面提示或脚本日志 |
| `realtime_available` | 是否可进入实时页 | 控制按钮可用性 |
| `render_model` | 当前渲染模型 | 辅助联调判断 |
| `config_file` | 当前使用的 YAML 配置 | 运维诊断 |
| `selected_lam_asset_id` | 当前 LAM 资产 ID | 资源追踪 |
| `selected_lam_asset_status` | 当前 LAM 资产状态 | 初始化阶段展示 |

#### 2.3.6.18 RAG 接口与 GraphState 表

##### 2.3.6.18.1 RAG 接口表

| 接口 | 方法 | 主要字段 | 输出 | 核心文件 |
|---|---|---|---|---|
| `/api/sessions` | `POST` | `avatar_id`、`user_id`、`profile_seed` | `session_id` | `routes_sessions.py` |
| `/api/sessions/{session_id}/turns` | `POST` | `input_type`、`text_input`、`client_state` | `output_a`、`output_b`、`current_psych_state` | `routes_sessions.py` |
| `/api/sessions/{session_id}/end` | `POST` | `save_history` | `ended=true` | `routes_sessions.py` |

##### 2.3.6.18.2 GraphState 核心对象表

| 对象名 | 生产节点 | 主要内容 | 被谁消费 |
|---|---|---|---|
| `meta` | `create_turn()` | request_id、user_id、session_id、turn_id | 全图 |
| `turn_input` | `create_turn()` | text_input、input_type、client_state | 感知与检索 |
| `previous_context` | `load_context` | 历史摘要、baseline、profile、长期上下文 | 后续所有节点 |
| `perception_result` | `perception_stub` | text/audio/video 观察结果 | fusion、retrieval |
| `current_psych_state` | `fusion_node` | 当前情绪、风险、互动状态 | reassessment、output_a、output_b |
| `reassessment_result` | `reassessment_node` | 相对上一轮的变化判断 | output_b |
| `retrieval_context` | `retrieval_node` | 检索结果、上下文片段 | output_a、output_b |
| `output_a` | `decision_output_a` | 面向用户的回复 | safety、前端展示 |
| `output_b` | `decision_output_b` | 面向系统的状态写回与计划 | safety、writeback |

#### 2.3.6.19 RTC 初始化配置与数据通道协议表

##### 2.3.6.19.1 `/openavatarchat/initconfig` 返回字段

| 字段 | 含义 | 生产位置 | 消费位置 |
|---|---|---|---|
| `avatar_config.avatar_type` | 当前渲染模式，如 `lam` | `client_handler_lam.py` | 前端 store |
| `avatar_config.avatar_ws_route` | LAM 动作 websocket 路径 | `client_handler_lam.py` | `startWebRTC()` 后建 ws |
| `avatar_config.avatar_assets_path` | LAM zip 下载路径 | `client_handler_lam.py` | LAM 渲染器加载资产 |
| `rtc_configuration` | ICE / TURN 配置 | `client_handler_rtc.py` | `RTCPeerConnection` |
| `track_constraints` | 音视频轨约束 | handler 配置 | `fillStream()` |

##### 2.3.6.19.2 Data Channel 消息表

| 方向 | type / phase | 含义 | 生产位置 | 消费位置 |
|---|---|---|---|---|
| 前端 -> RTC | `chat` | 提交文本输入 | `VideoChat/index.vue` | `RtcStream.set_channel()` |
| 前端 -> RTC | `stop_chat` | 中断当前回复 | `VideoChat/index.vue` | `RtcStream.set_channel()` |
| RTC -> 前端 | `chat` | 字幕/文本片段 | `RtcStream.process_chat_history()` | `VideoChat/index.vue` |
| RTC -> 前端 | `avatar_end` | 一轮回复结束 | `RtcStream.process_chat_history()` | `VideoChat/index.vue` |
| RTC -> 前端 | `status: client_text_submitted` | 文本已进入链路 | `RtcStream.set_channel()` | `store.handleRtcStatus()` |
| RTC -> 前端 | `status: human_text_ready` | ASR 结果已生成 | `RtcStream.process_chat_history()` | `store.handleRtcStatus()` |
| RTC -> 前端 | `status: avatar_text_started` | 数字人开始回复 | `RtcStream.process_chat_history()` | `store.handleRtcStatus()` |
| RTC -> 前端 | `status: avatar_text_chunk` | 数字人正在回复 | `RtcStream.process_chat_history()` | `store.handleRtcStatus()` |
| RTC -> 前端 | `status: avatar_text_end` | 数字人回复完成 | `RtcStream.process_chat_history()` | `store.handleRtcStatus()` |
| RTC -> 前端 | `status: busy` | 当前通道忙或 VAD 禁用 | `RtcStream.set_channel()` | `store.handleRtcStatus()` |
| RTC -> 前端 | `status: interrupt_requested` | 已收到打断信号 | `RtcStream.set_channel()` | `store.handleRtcStatus()` |

#### 2.3.6.20 关键函数输入输出表

##### 2.3.6.20.1 管理后端关键函数

| 函数 | 所在文件 | 输入 | 输出 | 副作用 |
|---|---|---|---|---|
| `create_avatar()` | `backend/api/avatar.py` | `Request` | `AvatarResponse` | 解析表单、保存图片、调用 manager |
| `_parse_avatar_payload()` | `backend/api/avatar.py` | JSON 或 FormData | `payload dict` | 识别上传文件 |
| `AvatarManager.create_avatar()` | `avatar_manager.py` | `AvatarCreate` | `avatar_id` | 写 avatar json、rtc yaml、可选知识库创建 |
| `_apply_lam_settings()` | `avatar_manager.py` | `avatar_id`、`avatar_info` | 更新后的 `avatar_info` | 生成或选择 LAM 资产 |
| `_register_avatar_to_rag()` | `avatar_manager.py` | `avatar_id`、`avatar_info` | `knowledge_base_id` | 调用 RAG 服务 |
| `_generate_avatar_config()` | `avatar_manager.py` | `avatar_id`、`avatar_info`、`knowledge_base_id` | 配置 dict | 组装 handler 配置 |
| `prepare_rtc()` | `avatar_manager.py` | `avatar_id` | `RtcPrepareResponse` | 执行 RTC 切换脚本 |
| `upsert_generated_asset()` | `lam_asset_library.py` | `asset_id`、源图路径 | `LamAssetResponse` | 拷贝图片、创建 metadata、启动后台导出 |
| `_run_generation()` | `lam_asset_library.py` | `asset_id` | 无直接返回 | 生成 zip、更新状态 |

##### 2.3.6.20.2 前端与 RTC 关键函数

| 函数 | 所在文件 | 输入 | 输出 | 副作用 |
|---|---|---|---|---|
| `createAvatar()` | `prototype/api.ts` | `AvatarPayload`、图片文件 | `AvatarResponse` | 发起创建请求 |
| `prepareAvatarRtc()` | `prototype/api.ts` | `avatarId` | `RtcPrepareResponse` | 发起 RTC 预切换请求 |
| `loadPage()` | `AvatarChatPage.vue` | `avatarId` | 无 | 拉取 avatar、health、initconfig |
| `accessDevice()` | `store/index.ts` | 无 | 无 | 获取权限、枚举设备 |
| `fillStream()` | `store/index.ts` | 设备 ID | 无 | 建本地流、补模拟轨 |
| `startWebRTC()` | `store/index.ts` | 无 | 无 | 创建 peerConnection、绑定 data channel、启动渲染 |
| `handleRtcStatus()` | `store/index.ts` | status payload | 无 | 更新 ASR/VAD/内容调试状态 |
| `onSend()` | `VideoChat/index.vue` | 文本字符串 | 无 | 向 data channel 发送 `chat` |

##### 2.3.6.20.3 RAG 关键函数

| 函数 | 所在文件 | 输入 | 输出 | 副作用 |
|---|---|---|---|---|
| `create_turn()` | `routes_sessions.py` | `SessionTurnRequest` | `SessionTurnResponse` | 触发 graph.invoke |
| `build_graph()` | `builder.py` | `GraphDependencies` | graph runner | 组装顺序图 |
| `load_context()` | `nodes.py` | `GraphState` | 更新后的 state | 读取 memory / long term context |
| `retrieval_node()` | `nodes.py` | `GraphState` | 更新后的 state | 调检索编排器 |
| `decision_output_a()` | `nodes.py` | `GraphState` | 更新后的 state | 调 DeepSeek 产出主回复 |
| `decision_output_b()` | `nodes.py` | `GraphState` | 更新后的 state | 调 DeepSeek 产出内部状态 |
| `writeback_node()` | `nodes.py` | `GraphState` | 更新后的 state | 回写 memory store / milvus |
| `generate_output_a()` | `deepseek_client.py` | `graph_input` | `dict` | 调模型并校验 JSON schema |
| `generate_output_b()` | `deepseek_client.py` | `graph_input` | `dict` | 调模型并校验 JSON schema |

#### 2.3.6.21 代码链路的结构化结论

从以上图、表和链路可以得出三个明确结论。

第一，本项目已经具备较完整的平台型骨架，而不是只有一个“能说话的数字人页面”。因为从用户动作出发，系统确实存在稳定的前端页、管理接口、运行时 YAML、RAG 服务和 RTC 服务之间的多层转换。

第二，LAM 自定义形象链路已经被真正做成了“资产化运行链”，而不是简单的文件上传。因为上传图片后会进入 `AvatarManager -> LamAssetLibrary -> metadata/status -> asset zip -> RTC initconfig -> 前端渲染` 的完整链条。

第三，实时会话页已经不仅仅承担展示作用，而承担了状态观测和问题定位作用。因为前端展示的 ASR、VAD、内容、时延和阶段信息，背后对应的是 RTC data channel 和 RAG/Avatar handler 的真实运行状态，而不是页面本地伪造状态。

### 2.4 Web 端与交互实现

#### 2.4.1 数字人管理界面实现

项目当前已经实现数字人管理原型页面。用户可以通过列表页查看已有数字人，并从卡片上快速感知其形象来源、知识绑定情况和实时可用状态。对于处于初始化中的数字人，系统会明确给出不可进入提示，减少错误操作。

在创建页中，用户可填写数字人名称、角色设定、欢迎语、知识库绑定、音色选择和形象选择方式。其中，形象选择被拆分为“现有形象”和“自定义形象”两类，降低了理解成本，也让后续的自定义流程更易扩展为任务化页面。

#### 2.4.2 自定义形象交互实现

自定义形象是本项目的重要功能之一。用户上传图片后，系统并非简单保存头像，而是触发完整的 LAM 资产生成流程。前端会接收状态结果，并根据初始化状态对数字人卡片进行可用性控制。用户不需要理解底层导出过程，只需要知道“该数字人正在初始化”或“该数字人已经可实时使用”。

这一路径显著提升了平台的个性化能力。相比只能从预置角色中选择，当前方案允许用户基于自己的图片生成可运行的数字人形象，增强了应用场景的灵活性。

#### 2.4.3 实时会话界面实现

实时会话页当前已实现数字人形象加载、音视频会话和状态面板展示。系统会在会话过程中展示 ASR 识别结果、VAD 状态、内容生成状态、RTC/ICE/DC 通道信息和事件时间线。这样的设计具有双重价值：

1. 对普通使用者而言，可感知数字人是否“正在听”“正在思考”“正在回复”。
2. 对开发和联调人员而言，可快速观察实时链路具体卡在哪一段。

该页面并不只是一个视觉展示页，而是一个兼顾使用与调试的过渡性产品页面。

#### 2.4.4 文本调试与知识验证实现

除实时会话外，系统还保留了文本调试能力，用于验证数字人角色设定、知识绑定与 RAG 输出效果。这一页面在产品视角下未来可能被收拢为“调试模式”，但在当前开发阶段具有重要价值，因为它允许开发者在不引入 RTC 复杂性的情况下独立验证数字人回答逻辑。

通过文本调试与实时会话并行的结构，项目能够将“内容问题”和“实时链路问题”分层定位，提升问题排查效率。

### 2.5 远端部署与运维实现

#### 2.5.1 AutoDL 部署规范化

在远端部署上，项目已将管理后端、RAG 服务、RTC 服务和 TURN 服务纳入统一脚本管理。开发者可以通过规范化脚本快速完成远端服务启动、重启、停止和状态检查，而不再依赖零散命令逐个处理。

这种规范化工作虽然不直接体现在用户界面中，却直接决定了项目能否稳定迭代。对于需要频繁联调和切换配置的数字人系统而言，运维层的统一性本身就是一项关键工程能力。

#### 2.5.2 本地联调入口设计

在本地联调方面，项目通过统一脚本完成 SSH 隧道建立、前端开发服务启动和远端日志映射，从而形成固定的调试入口。例如，前端、管理后端、RAG 和 RTC 均对应稳定的本地访问地址，开发者只需启动一次联调环境即可持续开发和测试。

相较于早期手工端口转发方式，当前方案的可重复性明显更高，也更适合后续扩充为面向团队的开发规范。

#### 2.5.3 快照与回退机制

由于项目处于高频联调和多轮迭代阶段，系统还加入了代码快照机制。在每次重要修改前先保存当前代码状态，以便后续快速回退。该机制在实际开发中能够显著降低试验性修改带来的风险，尤其适合当前这种前后端、远端服务和本地环境共同变化的复杂项目。

---

## 第 3 章 创新性说明

### 3.1 LAM 形象资产化管理

本项目的重要创新点之一，是把自定义数字人形象从“临时导出结果”提升为“正式可管理资产”。传统做法往往只强调一次性生成成功，却没有把生成结果纳入统一列表、状态和调用体系。本项目则通过专门目录、资产 ID、状态管理和运行时资源封装，使 LAM 形象具备可生成、可复用、可选择、可回收的完整属性。

这一设计的价值在于：用户看到的不是一个技术过程，而是一个可持续使用的形象资源；系统维护者管理的也不再是一堆中间文件，而是一套正式资产库。

### 3.2 数字人配置与知识能力统一接入

本项目并未把数字人视为单纯的渲染角色，而是把身份、形象、声音、知识和实时运行能力统一归于一个数字人对象。通过这种统一对象模型，数字人可以在管理端完成配置，在知识服务中完成角色化回答，在 RTC 服务中完成形象化实时表达。

这一点的创新不在于某一个单独算法，而在于把多个原本割裂的模块统一成平台式对象。它使数字人真正成为可被配置和维护的业务单元，而不是多个配置文件与接口的松散拼接。

### 3.3 实时会话链路的预切换与可观测化

实时数字人最常见的问题并非模型回答不出来，而是用户进入页面时系统没有准备好。本项目通过 `rtc/prepare` 预切换机制，在用户进入实时对话前先完成配置切换，再允许前端继续加载。这一流程显著降低了形象错位、资源未准备完成和链路状态不一致等问题。

与此同时，项目没有把实时页设计为纯黑盒，而是补充了 ASR、VAD、文本状态、RTC/ICE/DC 状态和事件时间线等观测信息，使系统既能用于产品展示，也能用于工程调试。这种“面向运行状态的可观测化设计”是项目在实时链路上的一个重要增强点。

### 3.4 运维脚本规范化与快照回退机制

很多学生项目或原型系统在完成核心功能后，往往忽略部署和回退能力，导致后续迭代时频繁陷入环境不一致或无法恢复的困境。本项目在持续开发过程中同步整理了 AutoDL 运维脚本和本地联调脚本，并进一步引入代码快照机制。

这一做法的意义在于：平台的稳定性不仅依赖模型和页面，也依赖每次修改是否可追踪、每次部署是否可复现、每次异常是否可回退。从工程化角度看，这种运维与版本保护能力本身就是平台质量的一部分。

---

## 第 4 章 测试分析

### 4.1 功能联调与链路验证

截至当前阶段，项目已经完成多项关键链路验证。

第一，数字人管理链路已打通。系统能够完成数字人创建、编辑、删除、配置展示和详情查看，并能够基于数字人对象进入文本调试或实时会话。

第二，知识绑定链路已打通。数字人能够绑定对应知识库，并通过文本调试页验证角色化知识回答效果。

第三，LAM 资产接入链路已打通。系统能够完成“上传图片 -> 生成 LAM 资产 -> 资产列表可见 -> 数字人卡片状态联动 -> 实时页可调用”的完整闭环。

第四，实时会话链路已基本打通。项目能够在数字人配置切换后进入 RTC 页面，加载对应形象资源，并显示 ASR、VAD 和内容状态信息。

第五，运维与联调链路已规范化。远端服务启动、RTC 切换、本地端口访问、日志追踪和脚本同步等操作已形成统一入口。

整体来看，项目已经从“局部模块可运行”推进到“跨服务链路可联动”的阶段。

### 4.2 当前问题与后续改进

虽然项目已打通主干链路，但仍存在若干需要继续完善的问题。

第一，音色自定义尚未完全闭环。当前已完成参考音频上传和元数据管理，但“上传后直接变成可运行时音色资产”的能力仍需进一步补齐。

第二，前端仍偏联调原型。当前页面已满足开发验证，但距离真正面向普通用户的工作台式产品页面仍有差距，尤其是在任务中心、状态提示和页面统一性方面还有提升空间。

第三，长任务管理仍需增强。自定义形象初始化、音色克隆、知识导入等流程未来应当纳入统一任务中心，并提供进度、阶段和错误信息，而不仅仅是一个简单状态。

第四，RAG 实时性仍可继续优化。当前系统已完成知识问答与数字人绑定，但后续可将用户回复与心理状态分析拆分为同步快路径和异步更新路径，以进一步兼顾实时性和智能性。

第五，用户侧产品流程仍需收敛。后续应按“用户工作台”方案重构首页、创建流程、详情页和实时页，使普通用户能在更低理解成本下完成配置和使用。

---

## 第 5 章 总结与展望

### 5.1 项目成果总结

本项目围绕数字人的创建、配置、运行和运维，完成了一套较为完整的工程化平台雏形。其主要成果可概括为以下几点。

1. 建立了统一的数字人对象管理体系，使数字人具备可维护的配置结构。
2. 打通了自定义图片生成 LAM 形象并用于实时会话的关键闭环。
3. 实现了数字人与知识库的绑定，使数字人具备面向场景的知识回答能力。
4. 建立了基于 WebRTC 的实时交互链路，并提供状态观测能力。
5. 规范化整理了 AutoDL 远端运维与本地联调脚本，提升了持续开发效率。
6. 建立了代码快照与回退机制，为后续迭代提供安全保障。

综合来看，本项目已经具备从原型验证向平台化产品推进的基础条件。

### 5.2 应用价值与未来展望

从应用价值看，本项目适用于校园服务、企业咨询、品牌接待、知识问答、培训辅导和数字展示等多个场景。其优势在于平台可根据不同业务需求组合形象、知识和角色，从而快速形成具备具体风格和具体能力的数字人，而不是只能提供单一通用角色。

从未来展望看，项目仍有较大的拓展空间。后续可以围绕以下方向继续推进：

1. 将音色管理进一步资产化，形成完整的自定义声音闭环。
2. 将长任务统一纳入任务中心，实现状态、进度和错误可视化。
3. 完成前端用户工作台重构，增强普通用户使用体验。
4. 优化 RAG 推理链路，引入异步状态分析和更强的会话记忆机制。
5. 在更多业务场景中验证数字人平台的可迁移性和复用价值。

可以预见，随着形象、知识、声音和实时链路的进一步完善，数字人将不再只是演示型界面，而会成为真正承担服务职能的智能交互入口。本项目的意义，正是在于为这一方向提供一套可落地、可扩展、可维护的工程基础。

---

## 附：提交前建议补充信息

正式提交前，建议进一步补齐以下内容：

1. 赛题编号、赛题名称和团队信息。
2. 如需贴近正式格式，可补充目录页码、页眉页脚和统一字体说明。
3. 如需增强说服力，可追加系统界面截图、资产流程图和架构图。
4. 如需形成正式提交材料，可在当前版本基础上继续转排为 Word 或 PDF 版本。
