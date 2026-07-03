<template>
  <div class="knowledge-list">
    <h2 class="page-title">知识库</h2>
    <p class="page-desc">浏览企业知识库，了解各类文档资料</p>

    <div v-if="loading" class="loading-wrap">
      <el-skeleton :rows="3" animated />
    </div>

    <el-row v-else :gutter="20">
      <el-col :xs="24" :sm="12" :md="8" v-for="kb in list" :key="kb.id" style="margin-bottom:20px">
        <el-card shadow="hover" class="kb-card" @click="$router.push(`/user/qa/${kb.id}`)">
          <div class="kb-icon">
            <el-icon :size="40" color="#409eff"><Collection /></el-icon>
          </div>
          <h3 class="kb-name">{{ kb.name }}</h3>
          <p class="kb-desc">{{ kb.description || '暂无描述' }}</p>
          <div class="kb-meta">
            <el-tag size="small" type="info">{{ kb.doc_count }} 篇文档</el-tag>
          </div>
        </el-card>
      </el-col>

      <el-col :xs="24" v-if="list.length === 0">
        <el-empty description="暂无可用知识库" />
      </el-col>
    </el-row>
  </div>
</template>

<script setup>
import { ref, onMounted } from 'vue'
import { Collection } from '@element-plus/icons-vue'
import api from '../../api/index.js'

const list = ref([])
const loading = ref(true)

onMounted(async () => {
  try {
    const res = await api.get('/knowledge', { params: { per_page: 100 } })
    list.value = res.data.items
  } catch {} finally {
    loading.value = false
  }
})
</script>

<style scoped>
.knowledge-list {
  max-width: 1000px;
  margin: 0 auto;
}

.page-title {
  font-size: 24px;
  color: #303133;
  margin: 0 0 8px;
}

.page-desc {
  color: #909399;
  margin: 0 0 24px;
}

.loading-wrap {
  padding: 40px;
  background: #fff;
  border-radius: 8px;
}

.kb-card {
  cursor: pointer;
  transition: transform 0.2s, box-shadow 0.2s;
}

.kb-card:hover {
  transform: translateY(-4px);
  box-shadow: 0 8px 24px rgba(0,0,0,0.1);
}

.kb-icon {
  text-align: center;
  margin-bottom: 12px;
}

.kb-name {
  font-size: 16px;
  font-weight: 600;
  color: #303133;
  margin: 0 0 8px;
  text-align: center;
}

.kb-desc {
  font-size: 13px;
  color: #909399;
  margin: 0 0 12px;
  line-height: 1.5;
  display: -webkit-box;
  -webkit-line-clamp: 2;
  -webkit-box-orient: vertical;
  overflow: hidden;
}

.kb-meta {
  text-align: center;
}
</style>
