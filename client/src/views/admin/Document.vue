<template>
  <div class="document-manage">
    <!-- 导航 -->
    <div class="nav-bar">
      <el-button text @click="$router.push('/admin/knowledge')">
        <el-icon><ArrowLeft /></el-icon> 返回知识库
      </el-button>
      <span class="nav-title" v-if="kbInfo">知识库：{{ kbInfo.name }}</span>
    </div>

    <!-- 操作栏 -->
    <div class="toolbar">
      <div class="toolbar-left">
        <el-button type="primary" @click="showTextDialog(null)">
          <el-icon><EditPen /></el-icon> 新建文本
        </el-button>
        <el-button type="success" @click="uploadDialogVisible = true">
          <el-icon><Upload /></el-icon> 上传文件
        </el-button>
      </div>
      <el-input
        v-model="keyword"
        placeholder="搜索文档标题..."
        :prefix-icon="Search"
        clearable
        style="width:220px"
        @clear="loadList"
        @keyup.enter="loadList"
      />
    </div>

    <!-- 文档列表 -->
    <el-table :data="list" stripe style="width:100%" v-loading="loading">
      <el-table-column prop="id" label="ID" width="60" />
      <el-table-column prop="title" label="标题" min-width="160" />
      <el-table-column label="类型" width="80" align="center">
        <template #default="{ row }">
          <el-tag :type="getFileTagType(row.file_type)" size="small">
            {{ getFileTypeLabel(row.file_type) }}
          </el-tag>
        </template>
      </el-table-column>
      <el-table-column label="内容预览" min-width="300">
        <template #default="{ row }">
          <span class="content-preview">{{ row.content_preview || '（空）' }}</span>
        </template>
      </el-table-column>
      <el-table-column prop="create_time" label="创建时间" width="160" />
      <el-table-column label="操作" width="200" fixed="right">
        <template #default="{ row }">
          <el-button type="primary" link size="small" @click="showTextDialog(row)">编辑</el-button>
          <el-button type="danger" link size="small" @click="handleDelete(row)">删除</el-button>
        </template>
      </el-table-column>
    </el-table>

    <!-- 分页 -->
    <div class="pagination-wrap">
      <el-pagination
        v-model:current-page="page"
        v-model:page-size="perPage"
        :total="total"
        layout="total, prev, pager, next"
        @current-change="loadList"
      />
    </div>

    <!-- 文本编辑对话框 -->
    <el-dialog v-model="textDialogVisible" :title="isEdit ? '编辑文档' : '新建文本文档'" width="700px">
      <el-form ref="formRef" :model="form" :rules="rules" label-width="60px">
        <el-form-item label="标题" prop="title">
          <el-input v-model="form.title" placeholder="请输入文档标题" />
        </el-form-item>
        <el-form-item label="内容" prop="content">
          <el-input v-model="form.content" type="textarea" :rows="12" placeholder="请输入文档正文内容" />
        </el-form-item>
      </el-form>
      <template #footer>
        <el-button @click="textDialogVisible = false">取消</el-button>
        <el-button type="primary" :loading="saving" @click="handleSaveText">保存</el-button>
      </template>
    </el-dialog>

    <!-- 文件上传对话框 -->
    <el-dialog v-model="uploadDialogVisible" title="上传文档文件" width="580px">
      <div class="upload-area">
        <el-upload
          ref="uploadRef"
          drag
          multiple
          :action="uploadUrl"
          :headers="uploadHeaders"
          :data="{ kb_id: kbId }"
          :on-success="handleUploadSuccess"
          :on-error="handleUploadError"
          :before-upload="beforeUpload"
          :file-list="fileList"
          accept=".txt,.md,.pdf,.docx,.doc"
        >
          <el-icon class="upload-icon" :size="48"><UploadFilled /></el-icon>
          <div class="upload-text">
            <span>拖拽文件到此处，或<em>点击选择文件</em></span>
          </div>
          <template #tip>
            <div class="upload-tip">
              支持 .txt .md .pdf .docx .doc 格式，可一次选择多个文件
            </div>
          </template>
        </el-upload>
      </div>

      <div class="format-info">
        <span style="font-weight:600;color:#606266">支持的格式：</span>
        <el-tag size="small" style="margin:0 4px">TXT</el-tag>
        <el-tag size="small" type="success" style="margin:0 4px">Markdown</el-tag>
        <el-tag size="small" type="danger" style="margin:0 4px">PDF</el-tag>
        <el-tag size="small" type="primary" style="margin:0 4px">Word</el-tag>
      </div>

      <template #footer>
        <el-button @click="uploadDialogVisible = false">关闭</el-button>
      </template>
    </el-dialog>
  </div>
</template>

<script setup>
import { ref, computed, onMounted } from 'vue'
import { useRoute } from 'vue-router'
import { ElMessage, ElMessageBox } from 'element-plus'
import { ArrowLeft, EditPen, Upload, Search, UploadFilled } from '@element-plus/icons-vue'
import api from '../../api/index.js'

const route = useRoute()
const kbId = computed(() => parseInt(route.params.kbId))
const kbInfo = ref(null)

const list = ref([])
const loading = ref(false)
const page = ref(1)
const perPage = ref(10)
const total = ref(0)
const keyword = ref('')

// 文本编辑对话框
const textDialogVisible = ref(false)
const saving = ref(false)
const isEdit = ref(false)
const form = ref({ title: '', content: '' })
const editId = ref(null)

const rules = {
  title: [{ required: true, message: '请输入标题', trigger: 'blur' }],
  content: [{ required: true, message: '请输入内容', trigger: 'blur' }],
}

// 文件上传
const uploadDialogVisible = ref(false)
const fileList = ref([])
const uploadUrl = computed(() => `/api/document/upload`)
const uploadHeaders = computed(() => ({
  Authorization: 'Bearer ' + localStorage.getItem('token'),
}))

// 文件类型映射
const fileTypeMap = {
  text: { label: '文本', tag: 'info' },
  md: { label: 'Markdown', tag: 'success' },
  pdf: { label: 'PDF', tag: 'danger' },
  docx: { label: 'Word', tag: 'primary' },
  doc: { label: 'Word', tag: 'primary' },
}

const getFileTypeLabel = (type) => fileTypeMap[type]?.label || type
const getFileTagType = (type) => fileTypeMap[type]?.tag || 'info'

onMounted(async () => {
  try {
    const res = await api.get(`/knowledge/${kbId.value}`)
    kbInfo.value = res.data
  } catch {}
  loadList()
})

const loadList = async () => {
  loading.value = true
  try {
    const res = await api.get('/document', {
      params: { kb_id: kbId.value, page: page.value, per_page: perPage.value, keyword: keyword.value },
    })
    list.value = res.data.items
    total.value = res.data.total
  } catch {} finally {
    loading.value = false
  }
}

// 文本编辑
const showTextDialog = (row) => {
  if (row) {
    isEdit.value = true
    editId.value = row.id
    form.value = { title: row.title, content: row.content || '' }
  } else {
    isEdit.value = false
    editId.value = null
    form.value = { title: '', content: '' }
  }
  textDialogVisible.value = true
}

const handleSaveText = async () => {
  saving.value = true
  try {
    const payload = { ...form.value, kb_id: kbId.value }
    if (isEdit.value) {
      await api.put(`/document/${editId.value}`, payload)
      ElMessage.success('更新成功')
    } else {
      await api.post('/document', payload)
      ElMessage.success('创建成功')
    }
    textDialogVisible.value = false
    loadList()
  } catch {} finally {
    saving.value = false
  }
}

// 文件上传
const beforeUpload = (file) => {
  const ext = '.' + file.name.split('.').pop().toLowerCase()
  const allowed = ['.txt', '.md', '.pdf', '.docx', '.doc']
  if (!allowed.includes(ext)) {
    ElMessage.error(`不支持 ${ext} 格式`)
    return false
  }
  if (file.size > 16 * 1024 * 1024) {
    ElMessage.error('文件大小不能超过 16MB')
    return false
  }
  return true
}

const handleUploadSuccess = (res) => {
  if (res.code === 200) {
    ElMessage.success(res.message || '上传成功')
    loadList()
  } else {
    ElMessage.error(res.message || '上传失败')
  }
}

const handleUploadError = (err) => {
  ElMessage.error('上传失败，请重试')
}

const handleDelete = async (row) => {
  try {
    await ElMessageBox.confirm(`确认删除文档「${row.title}」？`, '警告', {
      confirmButtonText: '确认删除', cancelButtonText: '取消', type: 'warning',
    })
    await api.delete(`/document/${row.id}`)
    ElMessage.success('删除成功')
    loadList()
  } catch {}
}
</script>

<style scoped>
.document-manage {
  background: #fff;
  padding: 20px;
  border-radius: 8px;
}

.nav-bar {
  display: flex;
  align-items: center;
  gap: 12px;
  margin-bottom: 16px;
  padding-bottom: 12px;
  border-bottom: 1px solid #ebeef5;
}

.nav-title {
  font-size: 16px;
  font-weight: 600;
  color: #303133;
}

.toolbar {
  display: flex;
  justify-content: space-between;
  margin-bottom: 16px;
}

.toolbar-left {
  display: flex;
  gap: 8px;
}

.content-preview {
  color: #606266;
  font-size: 13px;
  line-height: 1.5;
}

.pagination-wrap {
  margin-top: 16px;
  display: flex;
  justify-content: flex-end;
}

.upload-area {
  margin-bottom: 16px;
}

.upload-icon {
  margin-bottom: 8px;
}

.upload-text {
  color: #606266;
  font-size: 14px;
}
.upload-text em {
  color: #409eff;
  font-style: normal;
}

.upload-tip {
  color: #909399;
  font-size: 12px;
  margin-top: 4px;
}

.format-info {
  padding: 12px 0;
  border-top: 1px solid #ebeef5;
  margin-bottom: 8px;
}
</style>