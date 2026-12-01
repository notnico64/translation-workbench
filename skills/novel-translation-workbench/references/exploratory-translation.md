# 早期探索性精细翻译与术语沉淀指南 (Exploratory Translation & Terminology Bootstrapping)

## 1. 阶段定位与核心目标
长篇小说或网文的前 3~5 章通常处于**世界观展开、核心角色登场、关键术语与行话涌现**的高动态期。
此阶段的核心目标不是盲目追求速度，而是：
1. **建立基准声音 (Voice Profiling)**：通过细致的角色对话与内心独白翻译，摸索并确立主要人物的口吻（如傲娇高贵腔、死宅吐槽腔、学术公文腔、冷面毒舌腔等）。
2. **快速沉淀术语库 (Terminology Accumulation)**：将所有核心人名、专有名词、亚文化行话、药理学/医学术语记录至 `glossary.md`，并在 `character-profiles.md` 记录人物关系网。
3. **高频深度人工审核 (High-Touch Human Review)**：每章的微小争议或文化双关均及时向用户提呈，由用户亲自定夺，确保后续批量的地基坚实。

---

## 2. 连续翻译和进度记录

用户可以在当前会话里继续完成章节的取材、起草和定稿。用交接文件、草稿、术语表和审核记录保存当前阶段与待定事项，方便后续继续。

## 3. 标准操作规程 (SOP)
1. **源文本规范化**：确保 Markdown 章节文本段落完整，空行规范。
2. **术语提取 (Sourcing)**：
   - 提取章节内所有专有名词与惯用语；
   - 编写 `sourcing-handoff.json`，并通过 `check_translation_context.py` 验证。
3. **逐行精细草拟 (Drafting)**：
   - 坚持 1:1 行级绝对对齐（每段译文与原文行号一一对应）；
   - 在 `drafting-notes.md` 中详实记录翻译考量与文化互文，并另存初稿供定稿核对。
4. **独立审校 (Independent Review)**：
   - 核验 SHA-256 校验码与段落对齐；
   - 在草稿记录中整理焦点问题；按[定稿流程](finalization.md)与用户逐项确认，在定稿阶段创建 `review-notes.md`。
5. **定稿与术语合并 (Finalization)**：
   - 用户确认后追加 `## Finalization record`；
   - 将用户认可的通用术语同步更新入全局 `glossary.md`。
