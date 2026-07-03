# -*- coding: utf-8 -*-
"""
文件解析服务
支持解析 PDF、DOCX、DOC、TXT 等常见文档格式，提取文本内容
"""
import os


class FileParser:
    """文件解析器 —— 将各类文档转换为纯文本"""

    SUPPORTED_TYPES = {
        '.txt': 'text',
        '.md': 'md',
        '.pdf': 'pdf',
        '.docx': 'docx',
        '.doc': 'doc',
    }

    @classmethod
    def parse(cls, file_path):
        """
        解析文件并提取文本内容
        :param file_path: 文件绝对路径
        :return: (文本内容, 文件类型标识)
        """
        ext = os.path.splitext(file_path)[1].lower()

        parser_map = {
            '.txt': cls._parse_text,
            '.md': cls._parse_text,
            '.pdf': cls._parse_pdf,
            '.docx': cls._parse_docx,
            '.doc': cls._parse_docx,
        }

        parser = parser_map.get(ext)
        if not parser:
            raise ValueError(f"不支持的文件格式: {ext}，支持: {', '.join(cls.SUPPORTED_TYPES.keys())}")

        try:
            content = parser(file_path)
        except Exception as e:
            # PDF 解析失败时尝试作为纯文本读取
            if ext == '.pdf':
                content = cls._parse_text_fallback(file_path)
            else:
                raise ValueError(f"文件解析失败: {e}")

        file_type = cls.SUPPORTED_TYPES.get(ext, 'text')
        return content, file_type

    @staticmethod
    def _parse_text(file_path):
        """解析纯文本文件 (.txt / .md)"""
        with open(file_path, 'r', encoding='utf-8', errors='replace') as f:
            content = f.read()
        # 移除 BOM
        if content.startswith('\ufeff'):
            content = content[1:]
        return content

    @staticmethod
    def _parse_text_fallback(file_path):
        """备用方案：以纯文本方式读取文件（用于解析失败时的降级）"""
        with open(file_path, 'r', encoding='utf-8', errors='replace') as f:
            content = f.read()
        if content.startswith('\ufeff'):
            content = content[1:]
        return content

    @staticmethod
    def _parse_pdf(file_path):
        """解析 PDF 文件 —— 使用 pypdf 逐页提取文本"""
        from pypdf import PdfReader

        reader = PdfReader(file_path)
        pages = []
        for page in reader.pages:
            text = page.extract_text()
            if text and text.strip():
                pages.append(text.strip())
        if not pages:
            # 尝试作为纯文本回退
            return FileParser._parse_text_fallback(file_path)
        return "\n\n".join(pages)

    @staticmethod
    def _parse_docx(file_path):
        """解析 Word 文件 (.docx) —— 使用 python-docx 提取段落文本"""
        from docx import Document as DocxDocument

        doc = DocxDocument(file_path)
        paragraphs = []
        for para in doc.paragraphs:
            if para.text.strip():
                paragraphs.append(para.text.strip())

        for table in doc.tables:
            for row in table.rows:
                row_texts = [cell.text.strip() for cell in row.cells if cell.text.strip()]
                if row_texts:
                    paragraphs.append(" | ".join(row_texts))

        return "\n".join(paragraphs) if paragraphs else "（Word 文档内容为空）"

    @staticmethod
    def get_file_type_label(ext):
        """获取文件类型的中文标签"""
        labels = {
            '.txt': '文本',
            '.md': 'Markdown',
            '.pdf': 'PDF',
            '.docx': 'Word',
            '.doc': 'Word',
        }
        return labels.get(ext.lower(), ext)