import uuid

from dmoj.error import InternalError
from dmoj.executors import executors
from dmoj.executors.base_executor import BaseExecutor
from dmoj.graders.standard import StandardGrader
from dmoj.utils.unicode import utf8bytes


class SignatureGrader(StandardGrader):
    def _generate_binary(self) -> BaseExecutor:
        executor = executors[self.language].Executor
        is_signature_gradable = getattr(executor, 'is_signature_gradable', False)
        ext = getattr(executor, 'ext', None)

        if is_signature_gradable and ext in ('c', 'cpp'):
            aux_sources = {}
            handler_data = self.problem.config['signature_grader']

            entry_point = self.problem.problem_data[handler_data['entry']]
            header = self.problem.problem_data[handler_data['header']]

            # HCMUS: header_after dua #include "<header>" xuong CUOI bai nop thay vi len dau.
            # Can cho bai "viet lop theo dac ta": main() cua giam khao dung truc tiep lop do
            # thi sinh dinh nghia, nen no phai duoc dich SAU dinh nghia lop va trong CUNG mot
            # don vi dich. Khi bat, main() that nam trong header nen khong duoc doi ten main,
            # va file entry phai la file rong (khong chua main).
            header_after = handler_data.get('header_after', False)
            submission_prefix = '' if header_after else f'#include "{handler_data["header"]}"\n'
            if not header_after and not handler_data.get('allow_main', False):
                submission_prefix += '#define main main_%s\n' % uuid.uuid4().hex
            submission_suffix = (
                f'\n#define DMOJ_HEADER_AFTER 1\n#include "{handler_data["header"]}"\n'
                if header_after else ''
            )

            aux_sources[self.problem.id + '_submission'] = (
                utf8bytes(submission_prefix) + self.source + utf8bytes(submission_suffix)
            )

            if header_after:
                # create_files() cua c_like_executor dua MOI khoa trong aux_sources vao
                # source_paths, nen header con bi g++ dich RIENG thanh precompiled header.
                # Dich rieng thi no thieu lop cua thi sinh va CE ngay, bat ke bai nop dung
                # hay sai. Boc bang mot cong tac chi bat khi header duoc nap tu bai nop:
                # dich rieng ra don vi dich rong, nap tu bai nop thi day du.
                header = b'#ifdef DMOJ_HEADER_AFTER\n' + utf8bytes(header) + b'\n#endif\n'

            aux_sources[handler_data['header']] = header
            entry = entry_point
            return executor(
                self.problem.id,
                entry,
                storage_namespace=self.problem.storage_namespace,
                aux_sources=aux_sources,
                defines=['-DSIGNATURE_GRADER'],
            )
        elif is_signature_gradable and ext == 'java':
            aux_sources = {}
            handler_data = self.problem.config['signature_grader']['java']

            entry_point = self.problem.problem_data[handler_data['entry']]

            if not self.problem.config['signature_grader'].get('allow_main', False):
                entry = entry_point
                aux_sources[self.problem.id + '_submission'] = self.source
            else:
                entry = self.source
                aux_sources[self.problem.id + '_lib'] = entry_point

            return executor(
                self.problem.id, entry, storage_namespace=self.problem.storage_namespace, aux_sources=aux_sources
            )
        else:
            raise InternalError('no valid runtime for signature grading %s found' % self.language)
