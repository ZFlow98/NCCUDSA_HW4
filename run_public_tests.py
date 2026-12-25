#!/usr/bin/env python3
"""Check the submission and run the provided public tests in separate processes."""
import argparse
import os
from pathlib import Path
import shutil
import subprocess
import sys
import tempfile

from submission_check import (REGIONS, blocks, reconstruct, forbidden_references,
                              compiled_symbol_check, submission_files, decode,
                              denial_flags, symbol_self_check, storage_suspect)
HERE=Path(__file__).resolve().parent
CASES=["partition_mixed","partition_equal","partition_range","sort_basic","sort_ranges"]


def main():
    ap=argparse.ArgumentParser()
    ap.add_argument('--check-submission',nargs='?',const='',metavar='ZIP',
                    help='check current quicksort.hpp or a final submission ZIP, without running tests')
    ap.add_argument('--cxx',default=os.environ.get('CXX','g++'))
    args=ap.parse_args()
    try:
        if args.check_submission:
            data,metadata_notice=submission_files(Path(args.check_submission))
            if 'quicksort.hpp' not in data:
                raise ValueError('Missing required header: quicksort.hpp')
            student=data['quicksort.hpp']
            missing=[name for name in ('README.md','ai_disclosure.md') if name not in data]
            if missing or metadata_notice:
                print('NOTICE: README.md and ai_disclosure.md are required; check archive contents.')
        else:
            student=decode((HERE/'quicksort.hpp').read_bytes())
        original=(HERE/'hw4_fixed_template.hpp').read_text(encoding='utf-8')
        blocks(student,REGIONS['quicksort.hpp'])
        code,fixed_ok=reconstruct(original,student,REGIONS['quicksort.hpp'])
        findings=forbidden_references(student)
    except (OSError,ValueError,RuntimeError,NotImplementedError) as exc:
        print(f'Submission format FAILED: {exc}')
        return 1
    except Exception as exc:
        # Includes malformed or encrypted ZIPs.
        print(f'Submission format FAILED: {exc}')
        return 1
    print('Submission format OK')
    if not fixed_ok:
        print('NOTICE: changes to fixed sections are restored during grading.')
    with tempfile.TemporaryDirectory(prefix='hw4_public_') as d:
        work=Path(d)
        for name in ('entry.hpp','test_support.hpp','partition_audit.hpp','public_tests.cpp'):
            shutil.copy2(HERE/name,work/name)
        (work/'quicksort.hpp').write_text(code,encoding='utf-8')
        supported,_=symbol_self_check(args.cxx)
        symbols=compiled_symbol_check(work,args.cxx)
        deny_all,deny_sort=denial_flags(findings,symbols)
        rejected=deny_all or deny_sort
        part=symbols.get('partition',{}); sort=symbols.get('sort',{})
        warning=storage_suspect(part)
        available=supported and all(symbols.get(role,{}).get('status')=='OK' for role in ('partition','sort'))
        if rejected:
            print('Implementation check FAILED (see Section 4 of the assignment):',flush=True)
            if 'TODO 1' in findings or part.get('algorithms'):
                print('partition3 or its helper uses a prohibited ready-made sorting, partition, or heap algorithm.')
            if part.get('allocations'):
                print('partition3 or its helper allocates heap memory (e.g. vector or new).')
            if not deny_all and ('TODO 2' in findings or sort.get('algorithms')):
                print('inPlaceQuickSort or its helper uses a prohibited ready-made sorting/partition algorithm.')
            if deny_all:
                print('Official grading: partition AND dependent quick-sort tests earn no credit.')
            else:
                print('Official grading: the quick-sort tests earn no credit; partition may still earn credit.')
            if findings: print('Source references:',findings)
            for role,info in symbols.items():
                for label in ('algorithms','allocations'):
                    if info.get(label): print('Technical detail:',role,label,info[label][0])
        elif findings:
            print('NOTICE: prohibited-looking source references; remove unused forbidden calls:',findings)
        if warning:
            print('REVIEW WARNING: possible variable-size or large temporary storage. '
                  'partition3 must not store a copy of the input range; inspect Section 4. '
                  'This warning is not by itself a deduction.')
            for detail in part.get('storage_warnings',[])[:2]+part.get('large_objects',[])[:2]:
                print('Technical detail:',detail)
        if not rejected and not warning and available:
            print('Compiled implementation checks OK',flush=True)
        if not available:
            print('NOTICE: compiled implementation check incomplete on this machine. '
                  'If possible use Linux (e.g. WSL, Docker with Ubuntu 24.04 plus g++ and binutils, '
                  'or a Linux workstation). Incomplete alone does not reduce your grade; '
                  'follow Section 4 and ensure the actual ZIP format and functional tests pass.')
            for role,info in symbols.items():
                if info.get('status')!='OK': print(role,info.get('status'),info.get('log','')[-500:])
        check_rc=1 if rejected else 2 if warning or not available else 0
        if args.check_submission is not None:
            return check_rc
        if rejected:
            print('Running public functional tests for learning/diagnosis only; passing them does not override restrictions.',flush=True)
        elif warning or not available:
            print('Running public functional tests; check the advisory message above.',flush=True)
        exe=work/('public_tests.exe' if os.name=='nt' else 'public_tests')
        try:
            result=subprocess.run([args.cxx,'-std=c++20','-O2','-Wall','-Wextra',
                '-pedantic','public_tests.cpp','-o',str(exe)],cwd=work,timeout=90)
            if result.returncode:
                return result.returncode
        except (OSError,subprocess.TimeoutExpired) as exc:
            print(f'Build failed: {exc}')
            return 1
        passed=0
        for case in CASES:
            try:
                result=subprocess.run([str(exe),case],cwd=work,timeout=8)
                passed+=result.returncode==0
            except subprocess.TimeoutExpired:
                print(f'FAIL {case}: timeout')
            except OSError as exc:
                print(f'FAIL {case}: {exc}')
        print(f'{passed}/{len(CASES)} public cases passed.')
        return check_rc if passed==len(CASES) else 1


if __name__=='__main__':
    sys.exit(main())
