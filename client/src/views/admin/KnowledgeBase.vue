<template>
  <div class="knowledge-manage">
    <!-- 操作栏 -->
    <div class="toolbar">
      <el-button type="primary" @click="showDialog(null)">
        <el-icon><Plus /></el-icon> 新建知识库
      </el-button>
      <el-input
        v-model="keyword"
        placeholder="搜索知识库..."
        :prefix-icon="Search"
        clearable
        style="width:240px"
        @clear="loadList"
        @keyup.enter="loadList"
      />
    </div>

    <!-- 知识库列表 -->
    <el-table :data="list" stripe style="width:100%" v-loading="loading">
      <el-table-column prop="id" label="ID" width="60" />
      <el-table-column prop="name" label="名称" min-width="140" />
      <el-table-column prop="description" label="描述" min-width="200" show-overflow-tooltip />
      <el-table-column prop="doc_count" label="文档数" width="80" align="center" />
      <el-table-column prop="creator_name" label="创建者" width="100" />
      <el-table-column label="状态" width="80" align="center">
        <template #default="{ row }">
          <el-tag :type="row.status === 1 ? 'success' : 'info'" size="small">
            {{ row.status === 1 ? '启用' : '禁用' }}
          </el-tag>
        </template>
      </el-table-column>
      <el-table-column prop="create_time" label="创建时间" width="160" />
      <el-table-column label="操作" width="220" fixed="right">
        <template #default="{ row }">
          <el-button type="primary" link size="small" @click="$router.push(`/admin/knowledge/${row.id}/documents`)">
            <el-icon><Document /></el-icon> 文档
          </el-button>
          <el-button type="primary" link size="small" @click="showDialog(row)">编辑</el-button>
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

    <!-- 新建/编辑对话框 -->
    <el-dialog v-model="dialogVisible" :title="isEdit ? '编辑知识库' : '新建知识库'" width="500px">
      <el-form ref="formRef" :model="form" :rules="rules" label-width="80px">
        <el-form-item label="名称" prop="name">
          <el-input v-model="form.name" placeholder="请输入知识库名称" />
        </el-form-item>
        <el-form-item label="描述" prop="description">
          <el-input v-model="form.description" type="textarea" :rows="4" placeholder="请输入知识库描述" />
        </el-form-item>
      </el-form>
      <template #footer>
        <el-button @click="dialogVisible = false">取消</el-button>
        <el-button type="primary" :loading="saving" @click="handleSave">保存</el-button>
      </template>
    </el-dialog>
  </div>
</template>

<script setup>
import { ref, onMounted } from 'vue'
import { ElMessage, ElMessageBox } from 'element-plus'
import { Plus, Search, Document } from '@element-plus/icons-vue'
import api from '../../api/index.js'

const list = ref([])
const loading = ref(false)
const page = ref(1)
const perPage = ref(10)
const total = ref(0)
const keyword = ref('')

const dialogVisible = ref(false)
const saving = ref(false)
const isEdit = ref(false)
const form = ref({ name: '', description: '' })
const editId = ref(null)

const rules = { name: [{ required: true, message: '请输入名称', trigger: 'blur' }] }

onMounted(() => loadList())

const loadList = async () => {
  loading.value = true
  try {
    const res = await api.get('/knowledge', { params: { page: page.value, per_page: perPage.value, keyword: keyword.value } })
    list.value = res.data.items
    total.value = res.data.total
  } catch {} finally {
    loading.value = false
  }
}

const showDialog = (row) => {
  if (row) {
    isEdit.value = true
    editId.value = row.id
    form.value = { name: row.name, description: row.description || '' }
  } else {
    isEdit.value = false
    editId.value = null
    form.value = { name: '', description: '' }
  }
  dialogVisible.value = true
}

const handleSave = async () => {
  saving.value = true
  try {
    if (isEdit.value) {
      await api.put(`/knowledge/${editId.value}`, form.value)
      ElMessage.success('更新成功')
    } else {
      await api.post('/knowledge', form.value)
      ElMessage.success('创建成功')
    }
    dialogVisible.value = false
    loadList()
  } catch {} finally {
    saving.value = false
  }
}

const handleDelete = async (row) => {
  try {
    await ElMessageBox.confirm(`确认删除知识库「${row.name}」？关联的文档也将被删除。`, '警告', {
      confirmButtonText: '确认删除', cancelButtonText: '取消', type: 'warning',
    })
    await api.delete(`/knowledge/${row.id}`)
    ElMessage.success('删除成功')
    loadList()
  } catch {}
}
</script>

<style scoped>
.knowledge-manage {
  background: #fff;
  padding: 20px;
  border-radius: 8px;
}

.toolbar {
  display: flex;
  justify-content: space-between;
  margin-bottom: 16px;
}

.pagination-wrap {
  margin-top: 16px;
  display: flex;
  justify-content: flex-end;
}
</style>
