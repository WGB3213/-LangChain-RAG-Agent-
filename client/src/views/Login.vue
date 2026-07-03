<template>
  <div class="login-container">
    <div class="login-card">
      <div class="login-header">
        <div class="logo-icon">
          <el-icon :size="40" color="#409eff"><Monitor /></el-icon>
        </div>
        <h2>企业知识库问答系统</h2>
        <p class="subtitle">Enterprise Knowledge Base Q&A System</p>
      </div>

      <el-tabs v-model="activeTab" class="login-tabs" stretch>
        <!-- 登录表单 -->
        <el-tab-pane label="登录" name="login">
          <el-form ref="loginFormRef" :model="loginForm" :rules="loginRules" label-width="0" size="large">
            <el-form-item prop="username">
              <el-input v-model="loginForm.username" placeholder="用户名" :prefix-icon="User" />
            </el-form-item>
            <el-form-item prop="password">
              <el-input v-model="loginForm.password" type="password" placeholder="密码" :prefix-icon="Lock" show-password />
            </el-form-item>
            <el-form-item>
              <el-button type="primary" size="large" :loading="loading" style="width:100%" @click="handleLogin">
                登 录
              </el-button>
            </el-form-item>
          </el-form>
        </el-tab-pane>

        <!-- 注册表单 -->
        <el-tab-pane label="注册" name="register">
          <el-form ref="registerFormRef" :model="registerForm" :rules="registerRules" label-width="0" size="large">
            <el-form-item prop="username">
              <el-input v-model="registerForm.username" placeholder="用户名" :prefix-icon="User" />
            </el-form-item>
            <el-form-item prop="nickname">
              <el-input v-model="registerForm.nickname" placeholder="昵称（选填）" :prefix-icon="EditPen" />
            </el-form-item>
            <el-form-item prop="email">
              <el-input v-model="registerForm.email" placeholder="邮箱（选填）" :prefix-icon="Message" />
            </el-form-item>
            <el-form-item prop="password">
              <el-input v-model="registerForm.password" type="password" placeholder="密码" :prefix-icon="Lock" show-password />
            </el-form-item>
            <el-form-item prop="confirmPassword">
              <el-input v-model="registerForm.confirmPassword" type="password" placeholder="确认密码" :prefix-icon="Lock" show-password />
            </el-form-item>
            <el-form-item>
              <el-button type="primary" size="large" :loading="loading" style="width:100%" @click="handleRegister">
                注 册
              </el-button>
            </el-form-item>
          </el-form>
        </el-tab-pane>
      </el-tabs>
    </div>
  </div>
</template>

<script setup>
import { ref, reactive } from 'vue'
import { useRouter } from 'vue-router'
import { ElMessage } from 'element-plus'
import { User, Lock, EditPen, Message, Monitor } from '@element-plus/icons-vue'
import api from '../api/index.js'

const router = useRouter()
const activeTab = ref('login')
const loading = ref(false)

// ---- 登录表单 ----
const loginForm = reactive({ username: '', password: '' })
const loginRules = {
  username: [{ required: true, message: '请输入用户名', trigger: 'blur' }],
  password: [{ required: true, message: '请输入密码', trigger: 'blur' }],
}

// ---- 注册表单 ----
const registerForm = reactive({
  username: '', nickname: '', email: '', password: '', confirmPassword: '',
})
const registerRules = {
  username: [{ required: true, message: '请输入用户名', trigger: 'blur' }],
  password: [{ required: true, message: '请输入密码', trigger: 'blur' }],
  confirmPassword: [
    { required: true, message: '请确认密码', trigger: 'blur' },
    {
      validator: (rule, value, callback) => {
        if (value !== registerForm.password) callback(new Error('两次密码不一致'))
        else callback()
      },
      trigger: 'blur',
    },
  ],
}

// ---- 登录操作 ----
const handleLogin = async () => {
  loading.value = true
  try {
    const res = await api.post('/auth/login', loginForm)
    const { token, user } = res.data
    localStorage.setItem('token', token)
    localStorage.setItem('userInfo', JSON.stringify(user))
    localStorage.setItem('userRole', user.role)
    ElMessage.success('登录成功')
    router.push(user.role === 'admin' ? '/admin/dashboard' : '/user/knowledge')
  } catch {
    // 错误已在拦截器中处理
  } finally {
    loading.value = false
  }
}

// ---- 注册操作 ----
const handleRegister = async () => {
  loading.value = true
  try {
    const res = await api.post('/auth/register', registerForm)
    const { token, user } = res.data
    localStorage.setItem('token', token)
    localStorage.setItem('userInfo', JSON.stringify(user))
    localStorage.setItem('userRole', user.role)
    ElMessage.success('注册成功')
    router.push('/user/knowledge')
  } catch {
    // 错误已在拦截器中处理
  } finally {
    loading.value = false
  }
}
</script>

<style scoped>
.login-container {
  display: flex;
  justify-content: center;
  align-items: center;
  min-height: 100vh;
  background: linear-gradient(135deg, #0f1923 0%, #1a2a3a 50%, #0d1b2a 100%);
  position: relative;
  overflow: hidden;
}

.login-container::before {
  content: '';
  position: absolute;
  width: 600px;
  height: 600px;
  border-radius: 50%;
  background: radial-gradient(circle, rgba(64,158,255,0.08) 0%, transparent 70%);
  top: -200px;
  right: -200px;
}

.login-container::after {
  content: '';
  position: absolute;
  width: 400px;
  height: 400px;
  border-radius: 50%;
  background: radial-gradient(circle, rgba(64,158,255,0.06) 0%, transparent 70%);
  bottom: -100px;
  left: -100px;
}

.login-card {
  width: 420px;
  padding: 40px;
  background: rgba(255, 255, 255, 0.95);
  border-radius: 16px;
  box-shadow: 0 20px 60px rgba(0, 0, 0, 0.3);
  position: relative;
  z-index: 1;
}

.login-header {
  text-align: center;
  margin-bottom: 30px;
}

.logo-icon {
  margin-bottom: 12px;
}

.login-header h2 {
  font-size: 24px;
  color: #1a2a3a;
  margin: 0 0 6px;
}

.subtitle {
  font-size: 13px;
  color: #909399;
  margin: 0;
}

.login-tabs {
  margin-top: 10px;
}
</style>
