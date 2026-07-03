import { createRouter, createWebHistory } from 'vue-router'

// 路由配置
const routes = [
  {
    path: '/login',
    name: 'Login',
    component: () => import('../views/Login.vue'),
  },
  {
    path: '/admin',
    component: () => import('../layout/AdminLayout.vue'),
    redirect: '/admin/dashboard',
    children: [
      {
        path: 'dashboard',
        name: 'AdminDashboard',
        component: () => import('../views/admin/Dashboard.vue'),
        meta: { title: '控制台', icon: 'DataAnalysis' },
      },
      {
        path: 'knowledge',
        name: 'AdminKnowledge',
        component: () => import('../views/admin/KnowledgeBase.vue'),
        meta: { title: '知识库管理', icon: 'Collection' },
      },
      {
        path: 'knowledge/:kbId/documents',
        name: 'AdminDocuments',
        component: () => import('../views/admin/Document.vue'),
        meta: { title: '文档管理', icon: 'Document' },
      },
      {
        path: 'users',
        name: 'AdminUsers',
        component: () => import('../views/admin/UserManage.vue'),
        meta: { title: '用户管理', icon: 'User' },
      },
    ],
  },
  {
    path: '/user',
    component: () => import('../layout/UserLayout.vue'),
    redirect: '/user/knowledge',
    children: [
      {
        path: 'knowledge',
        name: 'UserKnowledge',
        component: () => import('../views/user/KnowledgeList.vue'),
        meta: { title: '知识库' },
      },
      {
        path: 'qa',
        name: 'UserQA',
        component: () => import('../views/user/QAChat.vue'),
        meta: { title: '智能问答' },
      },
      {
        path: 'qa/:kbId',
        name: 'UserQAKB',
        component: () => import('../views/user/QAChat.vue'),
        meta: { title: '知识问答' },
      },
    ],
  },
  {
    path: '/:pathMatch(.*)*',
    redirect: '/login',
  },
]

const router = createRouter({
  history: createWebHistory(),
  routes,
})

// 路由守卫 —— 检查登录状态
router.beforeEach((to, from, next) => {
  const token = localStorage.getItem('token')
  if (to.path !== '/login' && !token) {
    next('/login')
  } else if (to.path === '/login' && token) {
    // 已登录时跳转至对应首页
    const role = localStorage.getItem('userRole')
    next(role === 'admin' ? '/admin/dashboard' : '/user/knowledge')
  } else {
    next()
  }
})

export default router
