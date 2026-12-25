#!/usr/bin/env python3
"""Shared student/teacher submission reconstruction and compiled checks."""
import os
import hashlib
from pathlib import Path, PurePosixPath
import re
import subprocess
import tempfile
import zipfile

HEADERS = ('quicksort.hpp',)
METADATA = ('README.md', 'ai_disclosure.md')

# Portable C++20 standard-library headers, including C compatibility headers.
# The installed compiler must actually provide the header. This is not a list
# of required headers and does not permit nonstandard/platform-specific includes.
STANDARD_HEADERS = frozenset('''
algorithm any array atomic barrier bit bitset cassert cctype cerrno cfenv
cfloat charconv chrono cinttypes climits clocale cmath codecvt compare complex
concepts condition_variable coroutine csetjmp csignal cstdarg cstddef cstdint
cstdio cstdlib cstring ctime cuchar cwchar cwctype deque exception execution
filesystem format forward_list fstream functional future initializer_list
iomanip ios iosfwd iostream istream iterator latch limits list locale map
memory memory_resource mutex new numbers numeric optional ostream queue random
ranges ratio regex scoped_allocator semaphore set shared_mutex source_location
span sstream stack stdexcept stop_token streambuf string string_view strstream
syncstream system_error thread tuple type_traits typeindex typeinfo unordered_map
unordered_set utility valarray variant vector version
assert.h ctype.h errno.h fenv.h float.h inttypes.h limits.h locale.h math.h
setjmp.h signal.h stdalign.h stdarg.h stdbool.h stddef.h stdint.h stdio.h
stdlib.h string.h time.h uchar.h wchar.h wctype.h
'''.split())
STANDARD_INCLUDE_LINE = re.compile(r'^[ \t]*#[ \t]*include[ \t]*<([A-Za-z0-9_.]+)>[ \t]*$', re.M)
# Preserve newline positions so preamble comparison can retain original lines
# outside the include section. Quoted strings are not comments.
COMMENT_OR_LITERAL = re.compile(r'//[^\n]*|/\*[\s\S]*?\*/|"(?:\\.|[^"\\\n])*"|\'(?:\\.|[^\'\\\n])*\'')


def without_comments(text):
    return COMMENT_OR_LITERAL.sub(
        lambda m: ''.join('\n' if c == '\n' else ' ' for c in m.group())
        if m.group().startswith('/') else m.group(), text)

REGIONS = {'quicksort.hpp': ['PRIVATE HELPERS', 'TODO 1', 'TODO 2']}
def normalized(text):
    return text.replace('\r\n','\n').replace('\r','\n')


def decode(raw):
    """Accept UTF-8 (with/without BOM) and traditional Chinese Windows CP950."""
    for encoding in ('utf-8-sig', 'cp950'):
        try:
            return raw.decode(encoding)
        except UnicodeDecodeError:
            pass
    raise ValueError('Unsupported text encoding; expected UTF-8 or CP950/Big5')


def comparable_fixed(parts):
    # Ignore indentation, trailing spaces and blank lines only. Do not remove
    # whitespace inside a line (which could change a string literal or token).
    return [[line.strip(' \t') for line in part.splitlines() if line.strip(' \t')]
            for part in parts]


def optional_includes(preamble, base_headers):
    """Extract standard headers and ignore comments in the initial preamble."""
    kept, extras = [], []
    seen_base = set()
    in_preamble = True
    for line, clean in zip(preamble.splitlines(keepends=True),
                           without_comments(preamble).splitlines(keepends=True)):
        if in_preamble:
            candidate = clean.strip()
            if not candidate:
                continue
            match = STANDARD_INCLUDE_LINE.fullmatch(candidate)
            if match and match.group(1) in STANDARD_HEADERS - base_headers:
                extras.append(match.group(1))
                continue
            if match and match.group(1) in base_headers:
                name = match.group(1)
                if name in seen_base:
                    continue
                seen_base.add(name)
            if re.fullmatch(r'#\s*(?:pragma\s+once|include\s*(?:<[^>]+>|"[^"]+"))', candidate):
                kept.append(candidate + '\n')
                continue
            in_preamble = False
        kept.append(line)
    return ''.join(kept), extras


def marker_pattern(action, name):
    # A whole-line comment, with tolerant whitespace. TODO1 and TODO 1 are
    # equivalent, as are //BEGIN... and /* BEGIN... */. Never span code lines.
    label=(r'TODO[ \t]*'+name[-1]) if name.startswith('TODO ') else r'PRIVATE[ \t]+HELPERS'
    words=action+r'[ \t]+'+label
    return re.compile(r'^[ \t]*(?://[ \t]*'+words+r'[ \t]*|/\*[ \t]*'+words+r'[ \t]*\*/[ \t]*)(?:\n|$)',re.M)


def blocks(text, regions):
    text = normalized(text)
    # Recognize complete single-line markers with tolerant comment formatting.
    pos, fixed, bodies = 0, [], []
    for name in regions:
        begin = list(marker_pattern('BEGIN', name).finditer(text))
        end = list(marker_pattern('END', name).finditer(text))
        if len(begin)!=1 or len(end)!=1 or not pos <= begin[0].start() < begin[0].end() <= end[0].start():
            raise ValueError(f'Missing, duplicate, or misplaced marker: {name}')
        fixed.append(text[pos:begin[0].end()]); bodies.append(text[begin[0].end():end[0].start()])
        pos=end[0].start()
    fixed.append(text[pos:]); return fixed,bodies


def reconstruct(original, student, regions):
    fixed, _ = blocks(original, regions)
    submitted, bodies = blocks(student, regions)
    # Only the initial preamble is an approved location for extra includes.
    # Preserve the first occurrence of each original include in the comparison.
    # Repeated standard headers in the initial preamble are harmless; removing
    # or reordering the first occurrences of instructor includes is logged as a notice.
    base_headers = {m.group(1) for m in STANDARD_INCLUDE_LINE.finditer(without_comments(fixed[0]))}
    fixed_compare, _ = optional_includes(fixed[0], base_headers)
    student_compare, extras = optional_includes(submitted[0], base_headers)
    # Keep standard-library headers for compilation even if the surrounding fixed
    # region differs. Placement and other fixed edits affect only the informational match below.
    # Do not import other directives or code from student fixed regions.
    extras.extend(m.group(1) for part in submitted
                  for m in STANDARD_INCLUDE_LINE.finditer(without_comments(part))
                  if m.group(1) in STANDARD_HEADERS - base_headers)
    match = comparable_fixed([fixed_compare, *fixed[1:]]) == comparable_fixed([student_compare, *submitted[1:]])
    result = ''.join(part+(bodies[i] if i<len(bodies) else '') for i,part in enumerate(fixed))
    prefix = ''.join(f'#include <{name}>\n' for name in sorted(set(extras)))
    return prefix + result, match


# The assignment prohibits transferring the task to ready-made standard
# sorting/partitioning algorithms. Detect explicit qualified references only.
# This deliberately does not flag unqualified names (a student may define a
# legitimate helper called sort or partition).
FORBIDDEN_STANDARD_ALGORITHMS = (
    'sort', 'stable_sort', 'partial_sort', 'partial_sort_copy',
    'sort_heap', 'nth_element', 'partition', 'stable_partition',
    'partition_copy', 'qsort',
)
SOURCE_NONCODE = re.compile(
    r'//[^\n]*|/\*[\s\S]*?\*/|(?:u8|u|U|L)?R"([^\s()\\]{0,16})\([\s\S]*?\)\1"'
    r'|"(?:\\[\s\S]|[^"\\])*"|\'(?:\\[\s\S]|[^\'\\])*\'')
FORBIDDEN_REFERENCE = re.compile(
    r'(?<![A-Za-z0-9_])std\s*::\s*(?:ranges\s*::\s*)?('
    + '|'.join(map(re.escape, FORBIDDEN_STANDARD_ALGORITHMS)) + r')\b')


def source_fingerprint(student):
    """Accidental regrade mismatch guard: ignore comments/blank lines, preserve code."""
    text=SOURCE_NONCODE.sub(lambda m: ''.join('\n' if c=='\n' else ' ' for c in m.group())
                           if m.group().startswith('/') else m.group(), normalized(student))
    code='\n'.join(line.strip() for line in text.splitlines() if line.strip())
    return hashlib.sha256(code.encode('utf-8')).hexdigest()


def forbidden_references(student):
    _, bodies = blocks(student, REGIONS['quicksort.hpp'])
    findings = {}
    for region, body in zip(REGIONS['quicksort.hpp'], bodies):
        # Blank comments and string/character literals; preserve token breaks.
        # Backslash-newline is removed as it is in C++ translation.
        code = re.sub(r'\\\n', '', body)
        code = SOURCE_NONCODE.sub(lambda m: ' ' * len(m.group()), code)
        hits = sorted(set(FORBIDDEN_REFERENCE.findall(code)))
        if hits:
            findings[region] = hits
    return findings


def submission_files(path):
    names=(*HEADERS,*METADATA)
    raw_files={}
    metadata_review=set()

    def problem(name, message):
        if name in HEADERS:
            raise ValueError(message)
        metadata_review.add(name)
        raw_files.pop(name, None)

    def put(name, read, invalid, label):
        if invalid:
            problem(name, f'Invalid submission file: {label}')
            return
        if name in raw_files or name in metadata_review:
            problem(name, f'Duplicate file: {name}')
            return
        try:
            raw_files[name]=read()
        except (OSError, ValueError, RuntimeError, zipfile.BadZipFile, NotImplementedError) as exc:
            problem(name, f'Cannot read {name}: {exc}')

    if path.is_dir():
        for directory, dirs, files in os.walk(path, followlinks=False):
            dirs[:] = [d for d in dirs if d != '__MACOSX' and not d.startswith('.')]
            for name in files:
                if name not in names:
                    continue
                f=Path(directory)/name
                invalid=f.is_symlink() or not f.is_file() or f.stat().st_size>512_000
                put(name, f.read_bytes, invalid, str(f))
    else:
        with zipfile.ZipFile(path) as z:
            for info in z.infolist():
                p=PurePosixPath(info.filename.replace('\\','/'))
                if info.is_dir() or p.name not in names or '__MACOSX' in p.parts:
                    continue
                invalid=(p.is_absolute() or '..' in p.parts or
                         re.match(r'^[A-Za-z]:',str(p)) or info.file_size>512_000)
                put(p.name, lambda: z.read(info), invalid, info.filename)
    data={}
    for name, raw in raw_files.items():
        try:
            data[name]=decode(raw)
        except ValueError as exc:
            if name in HEADERS:
                raise ValueError(f'{name}: {exc}') from exc
            metadata_review.add(name)
    return data, sorted(metadata_review)



# Inspect the linked executable at -O0 with unused function/data section
# garbage collection. This avoids charging a partition for allocations
# from a sorting-only helper that happens to be defined in the same header.
# Importantly, the probe files are compiled/linked, NEVER executed.
ALGORITHM_SYMBOL = re.compile(
    r'\bstd::(?:ranges::)?(?:__)?(?:sort|stable_sort|partial_sort|partial_sort_copy|'
    r'sort_heap|nth_element|partition|stable_partition|partition_copy|introsort_loop|introselect|'
    r'final_insertion_sort|insertion_sort|heap_select|inplace_stable_sort|merge_sort_with_buffer)\b'
    r'|\bstd::ranges::__\w*(?:sort|partition|nth_element)\w*\b')
HEAP_SYMBOL = re.compile(
    r'\bstd::(?:ranges::)?(?:__)?(?:make_heap|pop_heap|push_heap|adjust_heap|'
    r'sort_heap)\b|\bstd::ranges::__\w*(?:make_heap|pop_heap|push_heap|sort_heap)\w*\b')
EXTERNAL_ALGORITHM = re.compile(r'^qsort(?:_r|_s)?(?:@.*)?$')
EXTERNAL_ALLOC = re.compile(r'^(?:malloc|calloc|realloc|aligned_alloc|posix_memalign|memalign|valloc)(?:@.*)?$')
NEW_SYMBOL = re.compile(r'^operator new(?:\[\])?\((.*?)\)(?:@.*)?$')


def symbol_findings(lines, role):
    algorithms, allocations, large_objects = set(), set(), set()
    for line in lines:
        # GNU nm -C -S: address, optional byte size, type, name; undefined
        # symbols may lack address and size. Also accept the old nm -C form.
        match=re.match(r'^\s*(?:[0-9a-fA-F]+\s+)?(?:([0-9a-fA-F]+)\s+)?([A-Za-z?])\s+(.+?)\s*$',line)
        if not match:
            continue
        size, typ, name=match.groups()
        if role=='partition' and size and typ in 'bBdDuVvRrGgSs' and int(size,16)>16384:
            large_objects.add(f'{name} ({int(size,16)} bytes)')
        if (ALGORITHM_SYMBOL.search(name) or EXTERNAL_ALGORITHM.fullmatch(name)
                or (HEAP_SYMBOL.search(name) and (role=='partition' or re.search(r'\bEntry\s*\*',name)))):
            algorithms.add(name)
        if role=='partition':
            new=NEW_SYMBOL.fullmatch(name)
            # Placement new taking void* does not allocate heap storage.
            if EXTERNAL_ALLOC.fullmatch(name) or (new and not re.search(r'\bvoid\s*\*',new.group(1))):
                allocations.add(name)
    # Keep concise diagnostics, never discard symbols before scanning.
    return {'algorithms': sorted(algorithms)[:12], 'allocations': sorted(allocations)[:12],
            'large_objects': sorted(large_objects)[:12]}


def storage_warning_lines(log, source):
    """Advisory compiler warnings only; ignore warnings inside TODO 2 itself."""
    try:
        _, bodies=blocks(source,REGIONS['quicksort.hpp'])
        # Determine actual TODO 2 body line numbers in the reconstructed header.
        start=source[:marker_pattern('BEGIN','TODO 2').search(source).end()].count('\n')+1
        end=source[:marker_pattern('END','TODO 2').search(source).start()].count('\n')+1
    except (ValueError,AttributeError):
        start=end=-1
    hits=[]
    for line in log.splitlines():
        if not re.search(r'\[-W(?:vla[^\]]*|alloca[^\]]*|frame-larger-than[^\]]*)\]',line):
            continue
        loc=re.search(r'quicksort\.hpp:(\d+):',line)
        if loc and start<=int(loc.group(1))<end:
            continue
        # Do not count unsupported-flag messages as student evidence.
        if 'unknown warning option' in line or 'unrecognized command-line option' in line:
            continue
        if line not in hits:
            hits.append(line[:500])
    return hits[:12]


def storage_suspect(info):
    return bool(info.get('storage_warnings') or info.get('large_objects'))


def compiled_symbol_check(work, cxx, nm='nm'):
    work=Path(work)
    results={}
    for role in ('partition','sort'):
        call='(void)partition3(S,0,0);' if role=='partition' else 'inPlaceQuickSort(S,0,0);'
        src=f'hw4_probe_{role}.cpp'; exe=f'hw4_probe_{role}'+('.exe' if os.name=='nt' else '')
        # No allocations in the probe itself: a default empty vector.
        # argc condition keeps a real call in the linked image at -O0.
        (work/src).write_text('#include "quicksort.hpp"\n'
            'int main(int argc, char**) { std::vector<Entry> S; '
            'if (argc > 100) { '+call+' } return 0; }\n',encoding='utf-8')
        ldflag='-Wl,--gc-sections'
        if os.sys.platform=='darwin':
            ldflag='-Wl,-dead_strip'
        try:
            warn_flags=[]
            if role=='partition':
                # GCC and Clang on Linux accept these diagnostics. On Apple
                # platforms use only the portable VLA diagnostic.
                warn_flags=['-Wvla'] if os.sys.platform=='darwin' else [
                    '-Wvla','-Walloca','-Wframe-larger-than=16384']
            build=subprocess.run([cxx,'-std=c++20','-O0','-fno-inline','-ffunction-sections',
                '-fdata-sections',*warn_flags,src,ldflag,'-o',exe],cwd=work,
                stdout=subprocess.PIPE,stderr=subprocess.STDOUT,text=True,errors='replace',timeout=90)
            if build.returncode:
                results[role]={'status':'PROBE_BUILD_FAILED','log':build.stdout[-3000:]}
                continue
            # nm output can be much longer than the general grading log.
            # Read ALL of it, not a truncated log or an address-based set difference.
            with tempfile.TemporaryFile(mode='w+t',encoding='utf-8',errors='replace') as out:
                nmrun=subprocess.run([nm,'-C','-S',exe],cwd=work,stdout=out,
                    stderr=subprocess.PIPE,text=True,errors='replace',timeout=30)
                if nmrun.returncode:
                    results[role]={'status':'NM_FAILED','log':nmrun.stderr[-3000:]}
                    continue
                out.seek(0)
                results[role]={'status':'OK',**symbol_findings(out,role)}
                if role=='partition':
                    results[role]['storage_warnings']=storage_warning_lines(
                        build.stdout,(work/'quicksort.hpp').read_text(encoding='utf-8'))
        except (OSError,subprocess.TimeoutExpired) as exc:
            results[role]={'status':'PROBE_UNAVAILABLE','log':str(exc)}
    return results


def symbol_self_check(cxx,nm='nm'):
    """Trusted fixture: verify alias/ADL algorithm and allocation detection."""
    with tempfile.TemporaryDirectory(prefix='hw4_symbol_preflight_') as d:
        p=Path(d)
        (p/'quicksort.hpp').write_text('''#include <algorithm>
#include <cstdlib>
#include <utility>
#include <vector>
struct Entry {int key;int value;};
inline std::pair<int,int> partition3(std::vector<Entry>& S,int a,int b) {
    std::vector<Entry> tmp;
    tmp.push_back(S[a]);
    sort(S.begin()+a,S.begin()+b+1,[](Entry x,Entry y){return x.key<y.key;});
    return {a,b};
}
inline void inPlaceQuickSort(std::vector<Entry>& S,int a,int b) {
    namespace R = std::ranges;
    R::sort(S.begin()+a,S.begin()+b+1,{},&Entry::key);
    ::qsort(S.data(),S.size(),sizeof(Entry),[](const void*,const void*){return 0;});
}
''')
        got=compiled_symbol_check(p,cxx,nm)
        part=got.get('partition',{}); sort=got.get('sort',{})
        return (part.get('status')=='OK' and bool(part.get('algorithms')) and bool(part.get('allocations'))
                and sort.get('status')=='OK' and bool(sort.get('algorithms'))
                and any('qsort' in s for s in sort.get('algorithms',[]))),got


def extract_student_id(data):
    text=data.get('README.md','')
    match=re.search(r'(?im)(?:學號|Student[ \t]+ID|\bID)[ \t]*[:：][ \t]*([A-Za-z0-9][A-Za-z0-9_-]{4,24})(?=[ \t\r\n　]|$)',text)
    return match.group(1) if match else ''


def denial_flags(findings,symbols):
    part=symbols.get('partition',{}); sort=symbols.get('sort',{})
    deny_all=bool('TODO 1' in findings or
                  part.get('algorithms') or part.get('allocations'))
    deny_sort=bool(deny_all or 'TODO 2' in findings or sort.get('algorithms'))
    return deny_all,deny_sort
