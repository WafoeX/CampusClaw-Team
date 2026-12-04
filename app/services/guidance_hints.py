"""按题目明确给出的数量关系选择固定措辞。既不计算答案，也不拼接用户原文。"""

import re

# 每列按既有四槽顺序登记；一个主题只能改变措辞，不能新增动作或调用。
GROUPS = (
    (
        "把已知量分成三栏：有多少组、每组有多少、全部有多少。圈出题目要求的那一栏。",
        "画出几个同样大小的组，给组和组内的物品用不同标记。说说哪一种标记参与累计。",
        "逐组画一行，在行尾记累计量。看相邻两行之间增加了什么，再据此写出自己的做法。",
        "让组数保持不变，给每组各添一件。用图数一遍总量的变化，再检验你的做法是否一致。",
    ),
    (
        "把你的算式逐项对照情境：哪一项数的是组，哪一项数的是每组的物品？要找的总量究竟数什么？",
        "画一个空框代表一组，用点代表物品。把原做法放到图上，找出最先把框和点当作同一种量的地方。",
        "改用少量等大的组，逐组记录物品的累计量，再与原做法比较，找出出现分歧的一步。",
        "保持每组数量不变，只增加一组。先在图上预测总量应怎样变化，再看原做法与修正做法谁符合这个变化。",
    ),
)
CHANGE = (
    (
        "把起点和终点各写一行，配好每次观测的时刻或位置和对应读数。标出所求是一次读数、两次之差，还是每单位区间的变化。",
        "把两行中同一种量连起来，说明它在这段区间改变了多少；若问每单位的变化，再找出对应的区间长度。",
        "在图上标出前后两个状态，分别画出两种量的变化，再说明你的计算用到了哪两段，而不是只用了哪个端点。",
        "把起点和终点的读数同幅平移，间隔不变。预测这段变化该不该变，再用它检验只取末点读数的做法。",
    ),
    (
        "在原式中标出你用的是末点读数还是起点到终点的变化。若求每单位的变化，再核对用的是末端位置还是两点间隔。",
        "把起点与终点的两次观测成对抄入两行，比较对应的读数之差和区间长度。找出原做法第一次只用了一个端点的位置。",
        "先用同一段区间画出前后状态并标明各自的变化。若求每单位的变化，重新标明哪段变化对应哪段长度。",
        "只移动参考原点，让前后读数同幅改变。两点的间隔仍一样，检查只用末点的做法和你修正后的做法各会怎样变化。",
    ),
)
SAMPLING = (
    (
        "假设第一次已按题意取中。写下取出物的类别和下次的目标类别，圈出它们是否同类。按题意决定是否放回，再分别数目标类有多少、可选总数是多少。",
        "沿着第一次取中指定类别的情况想：取出物和下次目标是否同类？它是否放回？用这两个条件解释目标类数量怎样变，再单独说明可选总数怎样变。",
        "只画第一次已取中指定类别的分支，标出它与下次目标是否同类。按题意处理放回后，在分支上分两栏填入下次的目标类数量和可选总数。",
        "用小物件演一遍第一次取中指定类别的情形。认清取出物与下次目标是否同类，按题意决定是否放回。先只数目标类，再数全体，用可选总数和刚才的目标类数量核对你的预测。",
    ),
    (
        "假设第一次已经取中指定类别。你原来改动目标类数量时，取出物和下次目标是同类吗？它放回了吗？再看可选总数，单独给原做法里的每个改动找依据。",
        "停在第一次已取中指定类别的那一刻。在原记录上标出取出物与下次目标是否同类、是否已放回。分别重数目标类和可选总数，圈出原记录中最先对不上的一项。",
        "把第一次取中指定类别作为起点，画出下次选取前有哪些对象。按题意决定是否放回，标出取出物与下次目标是否同类，再用图上的目标类数量和可选总数重做原来那一步。",
        "检验原来的计数规则：保持放回条件不变，分别假设第一次取中的对象与下次目标同类、不同类。两种情况下都单独数目标类和可选总数，看原规则在哪种情况下说得通。",
    ),
)
UNITS = (
    (
        "把每个读数连同单位写在一起，先判断这些量能否用同一种单位表示。",
        "选一个共同的单位，画出两个单位之间的对应关系，说明改写时哪些数字会变、哪个实际量不变。",
        "给表格设两列，分别写原读数和换成共同单位的读数。用改写后的同一列完成比较。",
        "把一个读数换成另一个单位，再换回原单位。检验你采用的换算方向能不能回到原读数。",
    ),
    (
        "在原来的比较或算式旁标上每个数的单位，指出在哪一步把不同单位的数字当成可以直接比较。",
        "把同一个量改用较小的单位表示，先预测读数应变大还是变小，再对照原来的换算方向。",
        "选择一个共同单位，先重写各个读数，再只重做第一次出现单位差异的那一步。",
        "任选一个换算后的读数还原到最初的单位，用它核对原方法和修正方法是否保留了同一个实际量。",
    ),
)

CHANGE_MARKERS = re.compile(
    r"变化[量率]|增长[量率]|增量|变化了多少|初始[值量]|起始[值量]|起点.{0,50}终点|"
    r"(?:起初|原来|原有).{0,50}(?:后来|最后|现在)|起始.{0,50}(?:结束|最终)|初值.{0,50}末值|"
    r"(?:区间|一段时间).{0,30}变化|(?:平均|单位时间).{0,10}(?:速率|速度|变化)"
)
# 一次读数和一段区间容易混用。课程名词、单位变化问句及端点算法都能表达该关系。
RATE_MARKERS = re.compile(
    r"斜率|平均速率|(?:这段|该段|区间|全程|匀速).{0,16}速度|"
    r"(?:平均)?每(?:一|个)?(?:秒(?:钟)?|分(?:钟)?|小时|天|米|千米).{0,12}(?:增加|减少|升高|降低|升温|降温|变化|移动|增长)|"
    r"(?:时刻|时间|距离|位置|横坐标|纵坐标).{0,20}(?:之差|间隔).{0,20}(?:相比|相除|除以)"
)
OBSERVATION = re.compile(r"位置|位移|路程|距离|水位|温度|重量|电量|读数|纵坐标")
INTERVAL = re.compile(r"时间|时刻|前后|间隔|横坐标")
RATE_QUESTION = re.compile(r"速度|速率|快慢|每(?:秒|分|小时|天)")
ENDPOINT = re.compile(r"端点|末端|末点|终点|末值|末时刻|最后的?(?:点|坐标|读数|时刻)")
RATIO = re.compile(r"相比|相除|除以|除法|比值|作商")
# 单独出现“概率”“随机”“抽取”都不足以说明连续取样。
CHOICE_VERB = r"(?:取|选|挑|拿|摸|抽)"
ARBITRARY_PICK = re.compile(r"(?:任意?|随手)" + CHOICE_VERB)
COUNTED_PICK = CHOICE_VERB + r"(?:出|走|来|到|中)?(?:了)?"
MULTIPLE_PICK = re.compile(COUNTED_PICK + r"(?:[两二三四五六七八九十]|[2-9]\d*)")
DRAW = re.compile(
    r"抽(?:样|签|奖|取|出)|摸(?:取|出)|取(?:样|出)|选取|挑选|中签|抽.{0,6}次|摸.{0,6}次|"
    + ARBITRARY_PICK.pattern
    + "|"
    + COUNTED_PICK
    + r"(?:一|两|二|几|[1-9])"
)
NEXT_PICK = re.compile(
    r"(?:再|又|接着|随后|然后)(?:从[^，。；？]{1,20}[中里])?(?:再|随机|任意|随手)?"
    + CHOICE_VERB
    + r"(?!得|消|舍|证|名|景|款|悦|代)"
)
SELECTION_STATE = re.compile(
    r"放回|移[开出]|拿走|取走|放(?:在|到)(?:一边|一旁|旁边)|留在手中|剩[下余]|余下|不再(?:参与|参加)|重新加入"
)
SAMPLING_METHOD = re.compile(
    r"(?:有|无|不)放回(?:的)?(?:抽样|取样|抽签)|(?:抽样|取样|抽签)(?:时|后)?(?:有|无|不)放回"
)
RANDOM = re.compile(r"随机|概率|几率|可能性|抽签|抽样|取样|中签")
CHANCE_QUESTION = re.compile(
    r"(?:出现|先后|都|均|属于|选中|入选|拿到|取到|抽到|摸到|被选|中签)[^，。！？?]{0,16}的机会|"
    r"机会(?:有多大|是|会|是否|也|都|一样|相同|不同|多大|多少|变|增|减)|"
    r"(?:比较|计算|估计|求|多大|多少)[^。！？?]{0,25}机会"
)
REPEATED = re.compile(
    r"依次|连续|接连|先后|[两多]次|前一次|下一次|每次|第[二三两2-9](?:次|回|个|件|位|名|枚|项|张|只)"
)
RATE_REFERENCE = re.compile(
    r"(?:起点|原点|端点|起始|末端|末点|读数|截距|时间差|间隔|斜率)"
)
SAMPLE_REFERENCE = re.compile(
    r"分子|分母|放回|剩[下余]|原来的?(?:数量|比例)|前一次(?:结果|选)|这次(?:还|能|可)选|"
    r"(?:目标|类别|总数|总量).{0,24}(?:总数|总量|剩余|减少|变化|都减)|(?:第[一二12]|上一次|前一次).{0,22}(?:总数|总量|数量|机会|减少|减|扣)"
)
GROUP_MARKERS = re.compile(
    r"组数(?!据)|每组(?:数量|件数|多少)|等组|等份|(?:每|各)(?:一)?(?:组|盒|排|袋|筐|箱|盘|套|份|包|行|层|桌|束).{0,50}(?:共|合计|总)|组各"
)
UNIT_MARKERS = re.compile(
    r"换算|单位(?:不一致|不同|相同)|(?:不同|相同|统一|共同|计量)单位"
)
UNIT_FAMILIES = (
    re.compile(r"毫升|公升|(?<![上提晋回])升"),
    re.compile(r"毫米|厘米|分米|千米|公里|米"),
    re.compile(r"毫克|千克|公斤|克"),
    re.compile(r"秒钟?|分钟|小时"),
)


def sequential_sampling(question):
    draw = DRAW.search(question)
    if not draw:
        return False
    if SAMPLING_METHOD.search(question):
        return True
    repeats = REPEATED.search(question) or NEXT_PICK.search(question, draw.end())
    if not repeats and not (
        MULTIPLE_PICK.search(question) and SELECTION_STATE.search(question)
    ):
        return False
    return bool(
        RANDOM.search(question)
        or CHANCE_QUESTION.search(question)
        or (ARBITRARY_PICK.search(question) and SELECTION_STATE.search(question))
    )


def matching_topics(question):
    topics = []
    if (
        CHANGE_MARKERS.search(question)
        or RATE_MARKERS.search(question)
        or (
            OBSERVATION.search(question)
            and INTERVAL.search(question)
            and RATE_QUESTION.search(question)
        )
        or (ENDPOINT.search(question) and RATIO.search(question))
    ):
        topics.append(CHANGE)
    if GROUP_MARKERS.search(question):
        topics.append(GROUPS)
    if sequential_sampling(question):
        topics.append(SAMPLING)
    if UNIT_MARKERS.search(question):
        topics.append(UNITS)
    if not topics and any(
        len(set(units.findall(question))) >= 2 for units in UNIT_FAMILIES
    ):
        topics.append(UNITS)
    return topics


def topic_hints(question, *, mistake, history):
    """优先使用本题明确表达的关系；只为有承接线索的追问参考最近的本人问题。"""
    topics = matching_topics(question)
    if not topics and history:
        previous = next(
            (
                entry["content"]
                for entry in reversed(history)
                if entry["role"] == "user"
            ),
            "",
        )
        prior_topics = matching_topics(previous)
        generic_follow_up = re.fullmatch(
            r"(?:那|那么|请问|这道题)?(?:接下来|下一步|这个思路|这一步|然后|还是不懂|为什么)[^。！？?]{0,15}[？?。！]?",
            question,
        )
        if len(prior_topics) == 1 and (
            generic_follow_up
            or (prior_topics[0] is CHANGE and RATE_REFERENCE.search(question))
            or (
                prior_topics[0] is SAMPLING
                and (
                    SAMPLE_REFERENCE.search(question)
                    or (
                        (RANDOM.search(question) or CHANCE_QUESTION.search(question))
                        and REPEATED.search(question)
                    )
                )
            )
        ):
            topics = prior_topics
    if len(topics) == 1:
        return topics[0][1 if mistake else 0]
    return None
