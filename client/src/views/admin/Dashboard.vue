<template>
  <div class="dashboard">
    <!-- 统计卡片 -->
    <el-row :gutter="20" class="stat-row">
      <el-col :xs="12" :sm="8" :md="4" v-for="stat in stats" :key="stat.label">
        <el-card shadow="hover" class="stat-card">
          <div class="stat-inner">
            <el-icon :size="32" :color="stat.color"><component :is="stat.icon" /></el-icon>
            <div class="stat-info">
              <span class="stat-value">{{ stat.value }}</span>
              <span class="stat-label">{{ stat.label }}</span>
            </div>
          </div>
        </el-card>
      </el-col>
    </el-row>

    <!-- 图表区域 -->
    <el-row :gutter="20" class="chart-row">
      <el-col :xs="24" :md="16">
        <el-card shadow="hover">
          <template #header><span style="font-weight:600">近7天问答趋势</span></template>
          <div ref="trendChartRef" style="height:300px"></div>
        </el-card>
      </el-col>
      <el-col :xs="24" :md="8">
        <el-card shadow="hover">
          <template #header><span style="font-weight:600">知识库文档分布</span></template>
          <div ref="pieChartRef" style="height:300px"></div>
        </el-card>
      </el-col>
    </el-row>

    <!-- 反馈统计 -->
    <el-row :gutter="20" class="chart-row">
      <el-col :xs="24" :md="12">
        <el-card shadow="hover">
          <template #header><span style="font-weight:600">用户角色分布</span></template>
          <div ref="roleChartRef" style="height:260px"></div>
        </el-card>
      </el-col>
      <el-col :xs="24" :md="12">
        <el-card shadow="hover">
          <template #header><span style="font-weight:600">问答反馈统计</span></template>
          <div ref="feedbackChartRef" style="height:260px"></div>
        </el-card>
      </el-col>
    </el-row>
  </div>
</template>

<script setup>
import { ref, onMounted, nextTick, onUnmounted } from 'vue'
import * as echarts from 'echarts'
import api from '../../api/index.js'
import { User, Collection, Document, ChatDotSquare } from '@element-plus/icons-vue'

const trendChartRef = ref(null)
const pieChartRef = ref(null)
const roleChartRef = ref(null)
const feedbackChartRef = ref(null)

let trendChart = null, pieChart = null, roleChart = null, feedbackChart = null

const stats = ref([
  { label: '用户总数', value: 0, icon: 'User', color: '#409eff' },
  { label: '知识库', value: 0, icon: 'Collection', color: '#67c23a' },
  { label: '文档总数', value: 0, icon: 'Document', color: '#e6a23c' },
  { label: '问答总数', value: 0, icon: 'ChatDotSquare', color: '#f56c6c' },
])

onMounted(async () => {
  await loadStats()
})

const loadStats = async () => {
  try {
    const res = await api.get('/stats/dashboard')
    const data = res.data

    // 更新统计卡片
    stats.value = [
      { label: '用户总数', value: data.summary.user_count, icon: 'User', color: '#409eff' },
      { label: '知识库', value: data.summary.kb_count, icon: 'Collection', color: '#67c23a' },
      { label: '文档总数', value: data.summary.doc_count, icon: 'Document', color: '#e6a23c' },
      { label: '问答总数', value: data.summary.qa_count, icon: 'ChatDotSquare', color: '#f56c6c' },
    ]

    await nextTick()
    renderTrendChart(data.qa_trend)
    renderPieChart(data.kb_doc_distribution)
    renderRoleChart(data.user_role_stats)
    renderFeedbackChart(data.feedback_stats)
  } catch {}
}

const renderTrendChart = (trendData) => {
  if (trendChart) trendChart.dispose()
  trendChart = echarts.init(trendChartRef.value)
  trendChart.setOption({
    tooltip: { trigger: 'axis' },
    grid: { left: '3%', right: '4%', bottom: '3%', containLabel: true },
    xAxis: {
      type: 'category',
      data: trendData.map((d) => d.date),
      axisLabel: { color: '#909399' },
    },
    yAxis: {
      type: 'value',
      axisLabel: { color: '#909399' },
      splitLine: { lineStyle: { color: '#f0f0f0' } },
    },
    series: [{
      data: trendData.map((d) => d.count),
      type: 'line',
      smooth: true,
      areaStyle: {
        color: new echarts.graphic.LinearGradient(0, 0, 0, 1, [
          { offset: 0, color: 'rgba(64,158,255,0.3)' },
          { offset: 1, color: 'rgba(64,158,255,0.02)' },
        ]),
      },
      lineStyle: { color: '#409eff', width: 2 },
      itemStyle: { color: '#409eff' },
    }],
  })
}

const renderPieChart = (kbData) => {
  if (pieChart) pieChart.dispose()
  pieChart = echarts.init(pieChartRef.value)
  pieChart.setOption({
    tooltip: { trigger: 'item', formatter: '{b}: {c} 篇 ({d}%)' },
    series: [{
      type: 'pie',
      radius: ['40%', '70%'],
      center: ['50%', '50%'],
      data: kbData.map((d) => ({ name: d.name, value: d.count })),
      label: { color: '#606266', fontSize: 12 },
      itemStyle: {
        borderRadius: 4,
        borderColor: '#fff',
        borderWidth: 2,
      },
      color: ['#409eff', '#67c23a', '#e6a23c', '#f56c6c', '#9b59b6', '#1abc9c'],
    }],
  })
}

const renderRoleChart = (roleData) => {
  if (roleChart) roleChart.dispose()
  roleChart = echarts.init(roleChartRef.value)
  const total = roleData.admin + roleData.user
  roleChart.setOption({
    tooltip: { trigger: 'item', formatter: '{b}: {c} 人 ({d}%)' },
    series: [{
      type: 'pie',
      radius: '60%',
      center: ['50%', '50%'],
      data: [
        { name: '管理员', value: roleData.admin },
        { name: '普通用户', value: roleData.user },
      ],
      label: { color: '#606266', fontSize: 12 },
      color: ['#409eff', '#67c23a'],
      emphasis: {
        itemStyle: { shadowBlur: 10, shadowOffsetX: 0, shadowColor: 'rgba(0,0,0,0.2)' },
      },
    }],
  })
}

const renderFeedbackChart = (fbData) => {
  if (feedbackChart) feedbackChart.dispose()
  feedbackChart = echarts.init(feedbackChartRef.value)
  feedbackChart.setOption({
    tooltip: { trigger: 'axis', axisPointer: { type: 'shadow' } },
    grid: { left: '3%', right: '4%', bottom: '3%', containLabel: true },
    xAxis: {
      type: 'category',
      data: ['有用', '无用', '未反馈'],
      axisLabel: { color: '#909399' },
    },
    yAxis: {
      type: 'value',
      axisLabel: { color: '#909399' },
      splitLine: { lineStyle: { color: '#f0f0f0' } },
    },
    series: [{
      type: 'bar',
      barWidth: '40%',
      data: [
        { value: fbData.positive, itemStyle: { color: '#67c23a' } },
        { value: fbData.negative, itemStyle: { color: '#f56c6c' } },
        { value: Math.max(0, fbData.total - fbData.positive - fbData.negative), itemStyle: { color: '#dcdfe6' } },
      ],
      label: {
        show: true,
        position: 'top',
        color: '#606266',
      },
    }],
  })
}

onUnmounted(() => {
  trendChart?.dispose()
  pieChart?.dispose()
  roleChart?.dispose()
  feedbackChart?.dispose()
})
</script>

<style scoped>
.dashboard {
  max-width: 1400px;
}

.stat-row {
  margin-bottom: 20px;
}

.stat-card {
  margin-bottom: 20px;
}

.stat-inner {
  display: flex;
  align-items: center;
  gap: 16px;
}

.stat-info {
  display: flex;
  flex-direction: column;
}

.stat-value {
  font-size: 28px;
  font-weight: 700;
  color: #303133;
  line-height: 1.2;
}

.stat-label {
  font-size: 13px;
  color: #909399;
}

.chart-row {
  margin-bottom: 20px;
}
</style>
