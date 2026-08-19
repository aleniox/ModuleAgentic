import os


class DocEngine:
    def __init__(self):
        self.documents = {}
        self.current_file = None
        self.analysis_log = []
        self.answer_log = []

    def readDoc(self, file_path, page_start=None, page_end=None):
        if not os.path.exists(file_path):
            return f"Loi: Khong tim thay file '{file_path}'."

        ext = os.path.splitext(file_path)[1].lower()

        try:
            if ext in (".txt", ".md", ".csv", ".json", ".xml", ".yaml", ".yml"):
                with open(file_path, "r", encoding="utf-8") as f:
                    content = f.read()
            elif ext in (".pdf",):
                content = self._read_pdf(file_path, page_start, page_end)
            elif ext in (".docx",):
                content = self._read_docx(file_path)
            else:
                return f"Loi: Dinh dang file '{ext}' chua duoc ho tro."

        except Exception as e:
            return f"Loi khi doc file: {e}"

        self.documents[file_path] = content
        self.current_file = file_path
        preview = content.replace("\n", " ")
        return f"Da doc file '{os.path.basename(file_path)}' ({len(content)} ky tu).\nNoi dung (200 ky tu dau):\n{preview}..."

    def analyzeDoc(self, task, doc_content=None, output_format="text"):
        content = doc_content or self.documents.get(self.current_file, "")
        if not content:
            return "Loi: Chua co tai lieu nao trong bo nho. Hay goi `readDoc` truoc."
        self.analysis_log.append({"task": task, "file": self.current_file})
        return f"CAN_XU_LY_BOI_LLM: task='{task}', file='{self.current_file}', doc_length={len(content)}"

    def answerQuestion(self, question, file_path=None, question_type=None):
        content = self.documents.get(file_path or self.current_file, "")
        if not content:
            return "Loi: Chua co tai lieu. Hay goi `readDoc` truoc."
        qtype = question_type or self._detect_question_type(question)
        self.answer_log.append({"question": question, "type": qtype})
        return f"CAN_XU_LY_BOI_LLM: question='{question}', type='{qtype}', file='{file_path or self.current_file}'"

    def askUser(self, question):
        return f"[ASK_USER] {question}"

    def final_answer(self, answer):
        return f"KET_QUA:\n{answer}"

    def get_state(self):
        return {
            "loaded_files": list(self.documents.keys()),
            "current_file": self.current_file,
            "analysis_done": [a["task"] for a in self.analysis_log],
            "answers_done": len(self.answer_log),
        }

    def _detect_question_type(self, question):
        q = question.lower().strip()
        if q.startswith("who"):
            return "who"
        if q.startswith("what"):
            return "what"
        if q.startswith("where"):
            return "where"
        if q.startswith("when"):
            return "when"
        if q.startswith("why"):
            return "why"
        if q.startswith("how"):
            return "how"
        return "what"

    def _read_pdf(self, file_path, page_start, page_end):
        try:
            import PyPDF2
        except ImportError:
            try:
                import pdfplumber
            except ImportError:
                return "Loi: Can cai dat PyPDF2 hoac pdfplumber de doc PDF."
            with pdfplumber.open(file_path) as pdf:
                pages = pdf.pages
                if page_start:
                    pages = pages[page_start - 1 : page_end or len(pages)]
                return "\n\n".join(p.extract_text() or "" for p in pages)

        with open(file_path, "rb") as f:
            reader = PyPDF2.PdfReader(f)
            total = len(reader.pages)
            start = (page_start or 1) - 1
            end = page_end or total
            texts = []
            for i in range(start, min(end, total)):
                texts.append(reader.pages[i].extract_text() or "")
            return "\n\n".join(texts)

    def _read_docx(self, file_path):
        try:
            from docx import Document
        except ImportError:
            return "Loi: Can cai dat python-docx de doc file DOCX."
        doc = Document(file_path)
        return "\n".join(p.text for p in doc.paragraphs)
