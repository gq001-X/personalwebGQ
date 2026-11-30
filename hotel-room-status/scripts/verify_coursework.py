import argparse  # 读取可选证据输出位置。
import contextlib  # 捕获综合包的简短验证结果。
import hashlib  # 核验分项文件的交付版本。
import importlib.util  # 复用既有综合包校验器。
import io  # 保存综合包JSON输出。
import json  # 输出统一机器可读结果。
import math  # 比较Excel数值缓存。
import re  # 识别跨表公式依赖。
import sys  # 返回失败退出码。
from pathlib import Path  # 从脚本定位项目，支持在其他目录运行。
from zipfile import ZipFile  # 只读检查Office文件结构。
from xml.etree import ElementTree as ET  # 读取公式目标。
ROOT = Path(__file__).resolve().parents[1]  # 固定酒店项目目录。
DOCS = ROOT / 'docs'  # 定位独立交付文件。
PACKAGE = DOCS / '企业报价包'  # 定位原综合报价包。
NAMES = ('成本拆解表', 'Token月成本测算表', '部署方案对比表与推荐配置单', '客户ROI一页纸', '正式报价单')  # 必须具备五项成果。

def verify():  # 复查文件完整性、计算依据和副本一致性。
    """无入参；返回只读核验结果字典；文件缺失、校验不符或结构损坏时抛出异常，不修改交付件。"""  # 说明输入输出和失败行为。
    spec = importlib.util.spec_from_file_location('quote_check', PACKAGE / 'verify_quote_package.py')  # 加载项目自带校验器。
    checker = importlib.util.module_from_spec(spec)  # 不依赖额外Python包。
    spec.loader.exec_module(checker)  # 获取已有的金额和文件检查函数。
    captured = io.StringIO()  # 避免多段JSON混入输出。
    with contextlib.redirect_stdout(captured):  # 仅捕获综合包的机器输出。
        checker.main()  # 同时验证原有13项跨表关系及综合包哈希。
    combined = json.loads(captured.getvalue())  # 记录综合包实际检查结果。
    master, _ = checker.read_workbook(PACKAGE / '酒店项目-90天企业报价包.xlsx')  # 读取原版计算缓存。
    baseline = json.loads((DOCS / '分项提交核验.json').read_text(encoding='utf-8'))  # 使用已验收的分项基准。
    entries = baseline['文件']  # 读取五份校验记录。
    expected_names = {name + '.xlsx' for name in NAMES}  # 防止少检或意外新增同名记录。
    if len(entries) != 5 or {entry['文件'] for entry in entries} != expected_names:  # 基准本身也必须完整。
        raise ValueError('分项基准应包含五个互不重复的指定Excel文件。')  # 明确说明失败原因。
    results = []  # 保存逐项验证结果。
    for entry in entries:  # 每项均独立核验。
        file = DOCS / entry['文件']  # 路径已由指定文件名集合约束。
        if hashlib.sha256(file.read_bytes()).hexdigest() != entry['sha256']:  # 检测未经重新核验的编辑。
            raise ValueError(f'{file.name} 已变化，请重新计算并核验全套交付版本，勿直接覆盖基准哈希。')  # 不把修改过的旧快照当新版本。
        book, formulas = checker.read_workbook(file)  # 检查结构和公式错误缓存。
        if next(iter(book)) != entry['首表'] or len(book) != entry['页签数'] or formulas != entry['保留公式数']:  # 确认主表与公式仍保留。
            raise ValueError(f'{file.name} 页签或公式数量与交付记录不一致。')  # 不接受仅粘贴数值的替代文件。
        with ZipFile(file) as archive:  # 只读检查外链和引用。
            if any(name.startswith('xl/externalLinks/') for name in archive.namelist()):  # 独立提交不能依赖别的工作簿。
                raise ValueError(f'{file.name} 包含外部工作簿链接。')  # 阻止不可独立打开的文件通过。
            for member in archive.namelist():  # 遍历工作表XML。
                if not re.fullmatch(r'xl/worksheets/sheet\d+\.xml', member):  # 跳过无关资源和关系文件。
                    continue  # 只解析真正的工作表。
                for formula in ET.fromstring(archive.read(member)).findall('.//s:f', checker.NS):  # 检查公式引用完整性。
                    text = formula.text or ''  # 空公式保持可检查字符串。
                    refs = re.findall(r"'([^']+)'!", text)  # 当前作者统一使用带引号的工作表名。
                    if '#REF!' in text or any(ref not in book for ref in refs):  # 检测删除页签后产生的坏引用。
                        raise ValueError(f'{file.name} 存在缺失的公式引用。')  # 给出具体失败文件。
        numeric_count = 0  # 统计实际比对的数值。
        for sheet, cells in book.items():  # 新增文字说明页不参与计算对照。
            if sheet not in master:  # 原综合包没有提交说明页。
                continue  # 跳过纯说明内容。
            for address, value in cells.items():  # 对照保留页签的全部数值缓存。
                if isinstance(value, (int, float)):  # 不将共享字符串下标当作数值。
                    expected = master[sheet].get(address)  # 读取原版同位置数值。
                    if not isinstance(expected, (int, float)) or not math.isclose(value, expected, rel_tol=1e-12, abs_tol=1e-6):  # 使用金额足够小的容差。
                        raise ValueError(f'{file.name}:{sheet}!{address} 与综合包不一致。')  # 精确定位差异。
                    numeric_count += 1  # 保存本次实际检查数量。
        if book['0项目一页纸']['B5'] != 90:  # 90天是已确认范围。
            raise ValueError(f'{file.name} 实施周期不再是90天。')  # 防止周维护误改作业要求。
        results.append({'file':file.name, 'formulas':formulas, 'numeric_cells_compared':numeric_count, 'external_links':0, 'sha256_match':True})  # 不输出账号或私密运行数据。
    pairs = [('成本拆解表.csv','1-成本拆解表.csv'), ('Token月成本测算表.csv','3-Token月成本测算表.csv'), ('部署方案对比表与推荐配置单.csv','4-部署方案对比表与推荐配置单.csv'), ('推荐配置单.csv','4附-推荐配置单.csv'), ('客户ROI一页纸.csv','5-客户ROI一页纸.csv'), ('正式报价单.csv','6-正式报价单.csv'), ('客户ROI一页纸.docx','5-客户ROI一页纸.docx'), ('正式报价单.docx','6-正式报价单.docx')]  # 静态副本也必须对应同一版。
    for target, source in pairs:  # 核对两份Word和六份CSV。
        left, right = (DOCS / target).read_bytes(), (PACKAGE / source).read_bytes()  # 读取两个合法副本。
        if target.endswith('.csv'):  # Git可能正常转换文本换行。
            left, right = left.replace(b'\r\n',b'\n'), right.replace(b'\r\n',b'\n')  # 仅规范化换行，不改动内容。
        if left != right:  # Word按原字节比较，保证沿用此前分页。
            raise ValueError(f'{target} 与综合包导出版本不一致。')  # 防止Excel和Word报不同价格。
    return {'combined':combined, 'standalone':results, 'static_copies_checked':len(pairs), 'native_office_recalculated_this_run':False, 'scope':'文件哈希、OOXML结构、已有公式缓存及版本一致性；不替代修改后的Excel重算、模型实测或线上验收。'}  # 如实界定自动检查能力。

def main():  # 提供可复用的每周检查入口。
    """从命令行读取可选--output路径；输出统一JSON并返回0或1；检查或写入失败时返回错误，不自动更新基准。"""  # 说明失败行为。
    parser = argparse.ArgumentParser(description='只读复查企业报价综合包和五项独立交付文件。')  # 命令帮助。
    parser.add_argument('--output', type=Path, help='可选：同时保存本次JSON证据。')  # 只有用户明确指定时保存结果。
    args = parser.parse_args()  # 获取运行参数。
    try:  # 将可预期失败转换为统一返回结构。
        data = verify()  # 执行完整只读核验。
        result = {'ok':True, 'data':data, 'error':{'code':'', 'msg':''}}  # 成功结构与项目约定一致。
    except Exception as exc:  # 文件损坏或不一致不能报告通过。
        result = {'ok':False, 'data':None, 'error':{'code':'COURSEWORK_CHECK_FAILED', 'msg':str(exc)}}  # 保留具体失败位置。
    if args.output is not None:  # 输出路径来自本次显式命令。
        try:  # 证据写入失败也必须给出非零结果。
            args.output.parent.mkdir(parents=True, exist_ok=True)  # 创建受控输出目录。
            args.output.write_text(json.dumps(result, ensure_ascii=False, indent=2)+'\n', encoding='utf-8')  # 保存中文UTF-8证据。
        except OSError as exc:  # 不掩盖写入失败。
            result = {'ok':False, 'data':None, 'error':{'code':'EVIDENCE_WRITE_FAILED', 'msg':str(exc)}}  # 不把未保存的证据称作交付成功。
    print(json.dumps(result, ensure_ascii=False, indent=2))  # 输出便于老师复核的结果。
    return 0 if result['ok'] else 1  # 供命令行或后续自动化判断。

if __name__ == '__main__':  # 允许直接命令行运行。
    sys.exit(main())  # 按真实核验结果退出。
