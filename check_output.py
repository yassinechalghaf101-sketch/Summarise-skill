import sys, io, re
sys.stdout = io.TextIOWrapper(sys.stdout.buffer, encoding='utf-8', errors='replace')
with open('graph-theory-final-exam.html', 'r', encoding='utf-8') as f:
    content = f.read()
print('Size:', len(content))
print('Has script:', '<script>' in content)
print('Levels:', content.count('class="level"'))
print('Questions:', content.count('class="q"'))
print('Lab items:', content.count('type="checkbox"'))
print('Reorder sandboxes:', content.count('class="reorder"'))
print('Steppers:', content.count('class="stepper"'))
borders = re.findall(r'border:\s*[0-9.]+px\s+var\(--', content)
print('Remaining bare borders:', len(borders))
for label in ['Start', 'Process', 'Complete', 'Input', 'Transform', 'Output']:
    count = content.count(f'>{label}<')
    if count:
        print(f'  Generic "{label}" appears {count}x')