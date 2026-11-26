import csv  # 标准库读取单项CSV。
import json  # 读取交付校验清单。
import hashlib  # 验证已交付文件未意外变化。
from pathlib import Path  # 将操作限定在本脚本目录。
from zipfile import ZipFile  # 读取Excel和Word的OOXML内容。
import xml.etree.ElementTree as ET  # 解析原生公式和缓存。
ROOT = Path(__file__).resolve().parent  # 固定交付包位置。
NS = {'s': 'http://schemas.openxmlformats.org/spreadsheetml/2006/main'}  # Excel XML命名空间。

def read_workbook(path):  # 不依赖安装Excel或额外Python库。
    """入参为xlsx路径；返回各页单元格和公式总数，损坏或错误单元格时抛出异常。"""  # 说明入参与失败行为。
    output, formulas = {}, 0  # 初始化解析结果。
    with ZipFile(path) as z:  # 只读打开工作簿。
        relations = ET.fromstring(z.read('xl/_rels/workbook.xml.rels'))  # 定位各页实际文件。
        targets = {r.attrib['Id']: r.attrib['Target'] for r in relations}  # 建立关系映射。
        shared = []  # 兼容共享字符串。
        if 'xl/sharedStrings.xml' in z.namelist():  # 读取可选共享字符串表。
            shared = [''.join(n.itertext()) for n in ET.fromstring(z.read('xl/sharedStrings.xml'))]  # 拼接文字片段。
        for s in ET.fromstring(z.read('xl/workbook.xml')).find('s:sheets', NS):  # 遍历工作表清单。
            rid = s.attrib['{http://schemas.openxmlformats.org/officeDocument/2006/relationships}id']  # 读取页签关系。
            target = targets[rid]  # 获取实际路径。
            member = target.lstrip('/') if target.startswith('/') else 'xl/' + target  # 兼容两种合法路径。
            cells = {}  # 保存当前页数据。
            for c in ET.fromstring(z.read(member)).findall('.//s:c', NS):  # 逐单元格检查。
                t = c.attrib.get('t', 'n')  # 读取单元格类型。
                assert t != 'e', f"错误单元格 {s.attrib['name']}!{c.attrib['r']}"  # 不允许公式错误进入交付。
                v = c.find('s:v', NS)  # 读取计算缓存。
                raw = v.text if v is not None else ''  # 空格保持空值。
                if t == 'inlineStr': raw = ''.join(n.text or '' for n in c.findall('.//s:t', NS))  # 读取内联文字。
                if t == 's': raw = shared[int(raw)]  # 解析共享字符串索引。
                value = float(raw) if raw and t in ('n', 'b') else raw  # 数值缓存保留精度。
                cells[c.attrib['r']] = value  # 保存地址与值。
                formulas += c.find('s:f', NS) is not None  # 统计真正公式，不把文本当公式。
            output[s.attrib['name']] = cells  # 保留中文页签名。
    return output, formulas  # 返回只读结果。

def near(actual, expected):  # 使用小误差容忍浮点缓存。
    """入参为两个数值；相近则无返回，超出误差或类型错误时抛出异常。"""  # 函数说明。
    assert isinstance(actual, (int, float)) and abs(actual - expected) < 1e-6, (actual, expected)  # 坚持精确核对。

def main():  # 执行课程包整体复核。
    """无入参；打印核验摘要，任一文件或金额不符时以异常退出。"""  # 函数说明。
    book, count = read_workbook(ROOT / '酒店项目-90天企业报价包.xlsx')  # 读取Excel导出缓存。
    assert len(book) == 11 and count == 435  # 确认完整11页和435公式。
    near(book['6正式报价单']['D14'], 100974)  # 正式总报价。
    near(book['6正式报价单']['D15'], 11740)  # 年续费。
    near(book['2人天估算']['G27'], 77934)  # 保留原人力金额。
    near(book['1成本拆解表']['E28'], 83182.18390804598)  # 独立内部成本。
    near(book['90天实施计划']['B12'], 90)  # 阶段合计90自然日。
    near(book['90天实施计划']['D14'], 34.8)  # 人天与日历分开。
    near(book['3Token月成本']['B14'], (1120*1700+120*1600+8*2200)*1.1)  # 独立计算输入Token。
    near(book['3Token月成本']['B15'], (1120*240+120*350+8*500)*1.1)  # 独立计算输出Token。
    near(book['3Token月成本']['B19'], 0)  # 本地API年费。
    near(book['4部署与配置']['B57'], 0)  # 按课件API专属算力固定投入为0。
    near(book['4部署与配置']['B67'], book['1成本拆解表']['E25'])  # 服务器跨表一致。
    near(book['5客户ROI一页纸']['B19'], (1260-101319.6)/101319.6)  # 使用最终报价及90天延迟重算ROI。
    near(book['5客户ROI一页纸']['C71'], 33*140-100974-2*11740-36*28.8)  # 36月现金流含两次续费。
    for row in list(range(6, 16)) + [18]: near(book['核对与来源'][f'B{row}'], 0)  # 所有金额勾稽必须为0。
    for row in (16, 17): assert book['核对与来源'][f'B{row}'] == '通过'  # 两项状态通过。
    for path in ROOT.glob('*.csv'):  # 检查中文CSV结构。
        rows = list(csv.reader(path.open(encoding='utf-8-sig', newline='')))  # 正确处理引号和千分位。
        assert rows and len({len(row) for row in rows}) == 1, path.name  # 不允许错列。
    for name in ('5-客户ROI一页纸.docx', '6-正式报价单.docx'):  # 检查Word结构及金额。
        with ZipFile(ROOT / name) as z:  # 只读解包。
            text = ''.join(ET.fromstring(z.read('word/document.xml')).itertext())  # 提取可编辑正文。
            assert '100,974.00' in text and '90' in text, name  # 总报价和周期同时出现。
            assert b'<w:pBdr' not in z.read('word/document.xml')  # 文档不存在标题装饰边框。
    manifest_path = ROOT / '交付文件校验.json'  # 如有清单则继续检验文件完整性。
    if manifest_path.exists():  # 兼容制作过程中的首次核验。
        manifest = json.loads(manifest_path.read_text(encoding='utf-8'))  # 读取哈希列表。
        for name, expected in manifest['sha256'].items():  # 逐一核对交付件。
            payload = (ROOT / name).read_bytes()  # 读取待核对文件。
            if Path(name).suffix not in ('.xlsx', '.docx'): payload = payload.replace(b'\r\n', b'\n')  # 文本统一换行，兼容Git在Windows和Linux的正常转换。
            actual = hashlib.sha256(payload).hexdigest()  # 二进制按原字节、文本按规范换行计算哈希。
            assert actual == expected, f'文件已变化，需重导出核验：{name}'  # 不能提交静态快照与表格不同步的包。
    print(json.dumps({'ok': True, 'sheets': len(book), 'formulas': count, 'quote': 100974, 'period_days': 90, 'reconciliation_checks': 13}, ensure_ascii=False))  # 输出机器可读验证结果。

if __name__ == '__main__':  # 允许直接运行。
    main()  # 任一失败都返回非零退出码。
