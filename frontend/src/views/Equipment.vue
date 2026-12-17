<template>
  <el-card style="max-width: 960px">
    <template #header>
      <div style="font-size: 16px; font-weight: bold">
        <span>器材管理</span>
      </div>
    </template>

    <div style="margin-bottom: 10px">
      <el-select
        v-model="params.gym_id"
        placeholder="选择健身房"
        clearable
        style="width: 180px; margin-right: 10px"
        @change="handleSearch"
      >
        <el-option v-for="lab in labOptions" :key="lab.id" :label="lab.name" :value="lab.id" />
      </el-select>
      <el-input
        placeholder="请输入名称或型号查询"
        v-model="params.keywords"
        clearable
        style="width: 240px; margin-right: 10px"
        @keyup.enter="handleSearch"
      />
      <el-button type="primary" :icon="Search" @click="handleSearch">查询</el-button>
      <el-button @click="handleReset">重置</el-button>
      <el-button type="success" :icon="Plus" @click="handleCreate" v-if="userInfo.role === 'admin'"
        >新增</el-button
      >
    </div>

    <el-table :data="tableData" v-loading="loading" style="width: 100%">
      <el-table-column label="图片" width="80">
        <template #default="{ row }">
          <el-avatar :size="40" :src="row.img">
            {{ row.name?.charAt(0) }}
          </el-avatar>
        </template>
      </el-table-column>
      <el-table-column prop="name" label="名称" width="140" />
      <el-table-column prop="spec" label="型号" show-overflow-tooltip />
      <el-table-column prop="gym_name" label="所属健身房" width="140" />
      <el-table-column prop="quantity" label="数量" width="80" />
      <el-table-column label="状态" width="90">
        <template #default="{ row }">
          <el-tag :type="row.status === 1 ? 'success' : 'warning'">
            {{ row.status === 1 ? '正常' : '维修' }}
          </el-tag>
        </template>
      </el-table-column>
      <el-table-column label="操作" width="150" fixed="right" v-if="userInfo.role === 'admin'">
        <template #default="{ row }">
          <el-button link type="primary" @click="handleEdit(row)">编辑</el-button>
          <el-button link type="danger" @click="handleDelete(row)">删除</el-button>
        </template>
      </el-table-column>
    </el-table>

    <div style="margin-top: 10px; text-align: right">
      <el-pagination
        background
        layout="total, prev, pager, next"
        :total="total"
        :current-page="params.page"
        :page-size="params.pageSize"
        @current-change="handlePageChange"
      />
    </div>
  </el-card>

  <el-dialog v-model="dialogVisible" :title="form.id ? '编辑器材' : '新增器材'" width="480">
    <el-form ref="formRef" :model="form" :rules="rules" label-width="80px">
      <el-form-item label="图片" prop="img">
        <el-upload
          class="avatar-uploader"
          :show-file-list="false"
          :http-request="uploadImg"
          accept=".jpg,.jpeg,.png,.gif,.webp"
          :before-upload="beforeImgUpload"
        >
          <img v-if="imageUrl" :src="imageUrl" class="avatar" />
          <el-icon v-else class="avatar-uploader-icon"><Plus /></el-icon>
        </el-upload>
      </el-form-item>

      <el-form-item label="健身房" prop="gym_id">
        <el-select v-model="form.gym_id" placeholder="请选择健身房" style="width: 100%">
          <el-option v-for="lab in labOptions" :key="lab.id" :label="lab.name" :value="lab.id" />
        </el-select>
      </el-form-item>

      <el-form-item label="名称" prop="name">
        <el-input v-model="form.name" :disabled="!!form.id" placeholder="请输入器材名称" />
      </el-form-item>

      <el-form-item label="型号" prop="spec">
        <el-input v-model="form.spec" placeholder="请输入型号规格" clearable />
      </el-form-item>

      <el-form-item label="说明" prop="description">
        <el-input type="textarea" v-model="form.description" placeholder="请输入说明" />
      </el-form-item>

      <el-form-item label="数量" prop="quantity">
        <el-input-number v-model="form.quantity" :min="1" />
      </el-form-item>

      <el-form-item label="状态" prop="status">
        <el-radio-group v-model="form.status">
          <el-radio :value="1">正常</el-radio>
          <el-radio :value="0">维修</el-radio>
        </el-radio-group>
      </el-form-item>
    </el-form>

    <template #footer>
      <el-button type="primary" :loading="submitting" @click="handleSubmit">保存</el-button>
      <el-button @click="dialogVisible = false">取消</el-button>
    </template>
  </el-dialog>
</template>

<script setup>
import { ref, reactive, watch, onMounted } from 'vue'
import { ElMessage, ElMessageBox } from 'element-plus'
import { Search, Plus } from '@element-plus/icons-vue'
import {
  createEquipment,
  deleteEquipment,
  getEquipmentPageList,
  updateEquipment
} from '@/api/equipment'
import { uploadFileApi } from '@/api/file'
import { getLabPageList } from '@/api/lab'
import { useUser } from '@/utils/user'

const { userInfo } = useUser()

const params = reactive({
  page: 1,
  pageSize: 10,
  keywords: '',
  gym_id: null
})

const loading = ref(false)
const submitting = ref(false)
const tableData = ref([])
const total = ref(0)
const dialogVisible = ref(false)
const formRef = ref(null)
const imageUrl = ref('')
const labOptions = ref([])

const form = reactive({
  id: null,
  gym_id: null,
  name: '',
  spec: '',
  description: '',
  img: '',
  quantity: 1,
  status: 1
})

const rules = {
  gym_id: [{ required: true, message: '请选择健身房', trigger: 'change' }],
  name: [{ required: true, message: '请输入器材名称', trigger: 'blur' }]
}

function resetForm() {
  Object.assign(form, {
    id: null,
    gym_id: null,
    name: '',
    spec: '',
    description: '',
    img: '',
    quantity: 1,
    status: 1
  })
  imageUrl.value = ''
}

function handleCreate() {
  resetForm()
  formRef.value?.clearValidate()
  dialogVisible.value = true
}

function handleEdit(row) {
  resetForm()
  Object.assign(form, {
    id: row.id,
    gym_id: row.gym_id,
    name: row.name,
    spec: row.spec,
    description: row.description,
    img: row.img,
    quantity: row.quantity,
    status: row.status
  })
  imageUrl.value = row.img || ''
  formRef.value?.clearValidate()
  dialogVisible.value = true
}

watch(
  () => form.img,
  (val) => {
    imageUrl.value = val || ''
  }
)

function beforeImgUpload(rawFile) {
  const imageTypes = ['image/jpeg', 'image/png', 'image/gif', 'image/webp']
  if (!imageTypes.includes(rawFile.type)) {
    ElMessage.error('只能上传图片')
    return false
  }
  if (rawFile.size / 1024 / 1024 > 2) {
    ElMessage.error('上传图片大小不能超过 2MB')
    return false
  }
  return true
}

async function uploadImg(options) {
  try {
    const res = await uploadFileApi(options.file)
    if (res.code === 200) {
      form.img = res.data.url
    } else {
      ElMessage.error(res.message || '上传失败')
    }
  } catch (e) {
    ElMessage.error('上传失败，请稍后重试')
  }
}

async function handleSubmit() {
  if (!formRef.value) return
  const valid = await formRef.value.validate().catch(() => false)
  if (!valid) return

  submitting.value = true
  try {
    const payload = {
      name: form.name,
      spec: form.spec,
      description: form.description,
      img: form.img,
      quantity: form.quantity,
      status: form.status
    }
    if (!form.id) {
      payload.gym_id = form.gym_id
    }

    const res = form.id ? await updateEquipment(form.id, payload) : await createEquipment(payload)

    if (res.code === 200) {
      ElMessage.success(form.id ? '保存成功' : '新增成功')
      dialogVisible.value = false
      load()
    } else {
      ElMessage.error(res.message || '操作失败')
    }
  } catch (e) {
    ElMessage.error('网络异常，请稍后重试')
  } finally {
    submitting.value = false
  }
}

async function handleDelete(row) {
  try {
    await ElMessageBox.confirm(`确认删除器材「${row.name}」？`, '提示', { type: 'warning' })
  } catch {
    return
  }

  try {
    const res = await deleteEquipment(row.id)
    if (res.code === 200) {
      ElMessage.success('删除成功')
      if (tableData.value.length === 1 && params.page > 1) {
        params.page -= 1
      }
      load()
    } else {
      ElMessage.error(res.message || '删除失败')
    }
  } catch (e) {
    ElMessage.error('网络异常，请稍后重试')
  }
}

const load = async () => {
  loading.value = true
  try {
    const res = await getEquipmentPageList({
      page: params.page,
      page_size: params.pageSize,
      keywords: params.keywords || undefined,
      gym_id: params.gym_id || undefined
    })
    if (res.code === 200) {
      tableData.value = res.data?.items || []
      total.value = res.data?.total || 0
    }
  } finally {
    loading.value = false
  }
}

const loadLabs = async () => {
  try {
    const res = await getLabPageList({ page: 1, page_size: 100 })
    if (res.code === 200) {
      labOptions.value = res.data?.items || []
    }
  } catch (e) {
    // 静默失败，不影响主功能
  }
}

const handleSearch = () => {
  params.page = 1
  load()
}

const handleReset = () => {
  params.keywords = ''
  params.gym_id = null
  params.page = 1
  load()
}

const handlePageChange = (page) => {
  params.page = page
  load()
}

onMounted(() => {
  loadLabs()
  load()
})
</script>

<style scoped>
.avatar-uploader .avatar {
  width: 120px;
  height: 120px;
  display: block;
  object-fit: cover;
}
</style>

<style>
.avatar-uploader .el-upload {
  width: 120px;
  height: 120px;
  border: 1px dashed var(--el-border-color);
  border-radius: 6px;
  cursor: pointer;
  position: relative;
  overflow: hidden;
  transition: var(--el-transition-duration-fast);
}
.avatar-uploader .el-upload:hover {
  border-color: var(--el-color-primary);
}
.el-icon.avatar-uploader-icon {
  font-size: 28px;
  color: #8c939d;
  width: 120px;
  height: 120px;
  text-align: center;
}
</style>
