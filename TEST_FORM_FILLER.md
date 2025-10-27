# Form Filler 测试指南

## 测试脚本说明

`test_form_filler.py` 提供了两种测试模式：

### 1. **字段检测模式** (推荐先运行)
只检测表单字段，不填充数据，用于调试为什么字段找不到。

```bash
python test_form_filler.py detect
```

**这个模式会：**
- 打开浏览器访问表单
- 列出页面上所有的 span 元素文本
- 测试4种不同的 XPath 选择器策略
- 显示哪个策略能找到字段
- 保持浏览器打开60秒供你检查

### 2. **完整填充测试模式**
从保存的 JSON 文件读取职位数据，测试完整的填充和提交流程。

```bash
python test_form_filler.py
```

**这个模式会：**
- 从 `data/jobs/` 读取最新的 JSON 文件
- 显示要填充的数据
- 打开浏览器填充表单
- 根据 `AUTO_SUBMIT_FORM` 决定是否提交
- 保持浏览器打开30秒供你检查

## 使用步骤

### Step 1: 确保环境配置正确

```bash
# .env
ENABLE_FORM_FILL=true
FORM_CONFIG_PATH=./src/forms/configs/lark_job_poster.json
AUTO_SUBMIT_FORM=false  # 测试时先设为false
LINKEDIN_HEADLESS=false  # 必须设为false才能看到浏览器
```

### Step 2: 确保有测试数据

如果 `data/jobs/` 目录下没有 JSON 文件，先运行一次 job search：
```bash
# 启动web界面，搜索1-2个职位
python -m src.web.app
```

或者手动创建测试数据文件 `data/jobs/test_job.json`：
```json
[
  {
    "company_name": "Test Company",
    "company_logo_url": "https://example.com/logo.png",
    "job_title": "Software Engineer",
    "location": "San Francisco, CA",
    "job_type": "Hybrid",
    "technical_skills": ["Python", "JavaScript", "React"],
    "language_skills": ["English", "French"],
    "apply_url": "https://example.com/apply",
    "job_responsibilities": "Build great software",
    "job_qualifications": "5+ years experience",
    "company_description": "Great company",
    "match_score": "4.5",
    "match_reason": "Good fit for your skills"
  }
]
```

### Step 3: 运行字段检测测试

```bash
python test_form_filler.py detect
```

**查看输出：**
- 找到了多少个 span 元素？
- 配置的字段名在不在列表中？
- 哪个 XPath 策略能找到字段？

**常见问题：**

1. **如果所有策略都失败** → 字段名不匹配
   - 检查输出中的 span 文本列表
   - 对比配置文件中的 `"name"` 字段
   - 注意空格、大小写、特殊字符

2. **如果策略4成功** (`//span[text()=" {field.name} "]`)
   - 说明字段名有前后空格
   - 但我们的 `normalize-space()` 应该处理这个
   - 可能是 XPath 语法问题

3. **如果策略2成功** (`contains()`)
   - 说明部分匹配可以，但精确匹配不行
   - 可能有隐藏字符或特殊空格

### Step 4: 运行完整填充测试

```bash
python test_form_filler.py
```

**观察浏览器：**
- 表单字段有没有被填充？
- 哪些字段成功了？哪些失败了？
- 查看终端日志找出原因

### Step 5: 测试提交功能

如果填充成功，测试提交：

```bash
# 修改 .env
AUTO_SUBMIT_FORM=true

# 重新运行测试
python test_form_filler.py
```

脚本会在填充后等待5秒，然后点击提交按钮。

## 日志解读

### ✅ 成功的日志
```
Filled field: Company Name = Google
Filled field: Job Title = Software Engineer
Filled 13/13 fields
Form filled for job: Software Engineer
✅ Form filling completed!
```

### ❌ 失败的日志
```
Text field not found: Company Name
WARNING Failed to fill field: Company Name
Filled 0/13 fields
❌ Form filling failed!
```

### 🔍 调试信息
```
Field: Company Name
  Type: text
  Source: company_name
  Required: True
  Extracted value: Google

Strategy 1: //span[normalize-space(text())="Company Name"]
  ❌ Not found
Strategy 2: //span[contains(text(), "Company Name")]
  ✅ FOUND!
  Actual text: ' Company Name '
```

## 常见修复方案

### 问题1: 字段名不匹配

**现象：** 所有策略都找不到字段

**解决：**
1. 运行 `python test_form_filler.py detect`
2. 查看输出的 span 文本列表
3. 修改 `src/forms/configs/lark_job_poster.json` 中的 `"name"` 字段，确保完全一致

例如：
```json
// 如果页面显示 "公司名称" 而不是 "Company Name"
{
  "name": "公司名称",  // 改成页面上的实际文本
  "field_type": "text",
  "source_field": "company_name"
}
```

### 问题2: normalize-space() 不生效

**现象：** Strategy 4 (`text()=" Name "`) 成功，但 Strategy 1 (`normalize-space()`) 失败

**解决：** 可能是 Playwright 的 XPath 实现问题，改用其他策略

修改 `src/forms/lark_filler.py`，将所有:
```python
f'//span[normalize-space(text())="{field.name}"]'
```

改为:
```python
f'//span[contains(text(), "{field.name}")]'
```

### 问题3: 提交按钮找不到

**现象：** 填充成功但提交失败 "Submit button not found"

**解决：**
1. 在浏览器中检查提交按钮的实际选择器
2. 修改 `src/forms/configs/lark_job_poster.json`:
```json
{
  "submit_selector": "button.actual-submit-button-class"
}
```

## 手动验证步骤

如果自动测试还是不行，手动验证：

1. 打开浏览器控制台 (F12)
2. 访问表单 URL
3. 在 Console 中测试 XPath：

```javascript
// 测试字段名查找
$x('//span[normalize-space(text())="Company Name"]')
$x('//span[contains(text(), "Company Name")]')
$x('//span[text()=" Company Name "]')

// 查看所有 span 文本
Array.from(document.querySelectorAll('span')).map(s => s.textContent)

// 测试提交按钮
document.querySelector('button.base-form-container_form_submit_btn')
```

## 需要帮助？

如果测试还是失败：

1. 运行 `python test_form_filler.py detect > debug.log`
2. 把 `debug.log` 和截图发给我
3. 或者把 `data/job_form.html` 的关键部分发给我

我可以帮你定位具体问题！
