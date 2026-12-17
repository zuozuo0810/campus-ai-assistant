<template>
  <div class="register-container">
    <div class="register-box">
      <h1 style="text-align: center; font-size: 30px">用户注册</h1>
      <div style="margin-top: 5px; margin-bottom: 30px">将大学生活变成一场养成游戏</div>
      <el-form :model="form" label-width="auto" style="max-width: 600px">
        <el-form-item label="账号">
          <el-input
            size="large"
            v-model="form.username"
            placeholder="Please enter your username"
            prefix-icon="User"
          />
        </el-form-item>
        <el-form-item label="密码">
          <el-input
            show-password
            type="password"
            size="large"
            v-model="form.password"
            placeholder="Please enter your password"
            :prefix-icon="Lock"
          />
        </el-form-item>
        <el-form-item label="确认密码">
          <el-input
            show-password
            type="password"
            size="large"
            v-model="form.confirmPassword"
            placeholder="Please enter your password again"
            :prefix-icon="Lock"
          />
        </el-form-item>
        <div>
          <el-button
            type="primary"
            size="large"
            style="width: 100%; margin-top: 18px"
            @click="register"
            :loading="loading"
            >注册</el-button
          >
          <div style="margin-top: 10px; text-align: right">
            已有账号？
            <router-link style="color: var(--el-color-primary)" type="primary" to="/login"
              >登入</router-link
            >
          </div>
        </div>
      </el-form>
    </div>
  </div>
</template>

<script setup>
import { reactive, ref } from 'vue'
import { useRouter } from 'vue-router'
import { User, Lock } from '@element-plus/icons-vue'
import { ElMessage } from 'element-plus'
import { registerApi } from '@/api/auth'

const router = useRouter()
const loading = ref(false)

const form = reactive({
  username: '',
  password: '',
  confirmPassword: ''
})

const register = async () => {
  if (form.password !== form.confirmPassword) {
    ElMessage.error('两次密码不一致')
    return
  }
  loading.value = true
  try {
    const res = await registerApi({
      username: form.username,
      password: form.password,
      name: form.username,
      role: 'student'
    })
    if (res.code === 200) {
      ElMessage.success('注册成功，请登录')
      router.push('/login')
    } else {
      ElMessage.error(res.message || '注册失败')
    }
  } catch (e) {
    ElMessage.error('网络异常，请稍后重试')
  } finally {
    loading.value = false
  }
}
</script>

<style scoped>
.register-container {
  display: flex;
  justify-content: center;
  align-items: center;
  height: 100vh;
}
.register-box {
  width: 380px;
  border-radius: 8px;
  box-shadow: 0 8px 24px rgba(0, 0, 0, 0.1);
  padding: 30px;
  text-align: center;
}
::v-deep .el-input__inner::placeholder {
  font-size: 12px;
}
</style>
