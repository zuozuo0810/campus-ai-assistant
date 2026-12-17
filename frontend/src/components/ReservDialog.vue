<template>
  <el-dialog v-model="internalVisible" :title="equipmentTitle" width="500" @close="resetForm">
    <el-form ref="formRef" :model="form" :rules="rules" label-width="100px">
      <el-form-item label="健身房"
        ><span>{{ labName }}</span></el-form-item
      >
      <el-form-item v-if="props.equipmentName" label="器材"
        ><span>{{ props.equipmentName }}</span></el-form-item
      >
      <el-form-item label="预约日期" prop="date">
        <el-date-picker
          v-model="form.date"
          type="date"
          placeholder="选择日期"
          value-format="YYYY-MM-DD"
          :disabled-date="disabledDate"
          style="width: 100%"
        />
      </el-form-item>
      <el-form-item label="开始时间" prop="start_time">
        <el-time-picker
          v-model="form.start_time"
          format="HH:mm"
          value-format="HH:mm"
          placeholder="开始时间"
          style="width: 100%"
        />
      </el-form-item>
      <el-form-item label="结束时间" prop="end_time">
        <el-time-picker
          v-model="form.end_time"
          format="HH:mm"
          value-format="HH:mm"
          placeholder="结束时间"
          style="width: 100%"
        />
      </el-form-item>
      <el-form-item label="备注" prop="remark">
        <el-input type="textarea" v-model="form.remark" placeholder="请输入备注" :rows="3" />
      </el-form-item>
    </el-form>
    <template #footer>
      <el-button @click="internalVisible = false">取消</el-button>
      <el-button type="primary" :loading="submitting" @click="handleSubmit">提交预约</el-button>
    </template>
  </el-dialog>
</template>

<script setup>
import { ref, reactive, computed } from 'vue'
import { ElMessage } from 'element-plus'
import { createReservation } from '@/api/reservation'

const props = defineProps({
  visible: Boolean,
  labId: Number,
  equipmentId: Number | null,
  labName: String,
  equipmentName: String | null
})
const emit = defineEmits(['update:visible'])

const equipmentTitle = computed(() => {
  if (props.equipmentId) return `预约器材 - ${props.labName}`
  return `预约健身房 - ${props.labName}`
})

const internalVisible = computed({
  get: () => props.visible,
  set: (val) => emit('update:visible', val)
})

const formRef = ref(null)
const submitting = ref(false)

const form = reactive({
  gym_id: props.labId,
  date: '',
  start_time: '',
  end_time: '',
  remark: ''
})

const rules = {
  date: [{ required: true, message: '请选择预约日期', trigger: 'change' }],
  start_time: [{ required: true, message: '请选择开始时间', trigger: 'change' }],
  end_time: [{ required: true, message: '请选择结束时间', trigger: 'change' }]
}

function disabledDate(date) {
  return date < new Date(new Date().setHours(0, 0, 0, 0))
}

function resetForm() {
  Object.assign(form, { gym_id: props.labId, date: '', start_time: '', end_time: '', remark: '' })
}

async function handleSubmit() {
  if (!formRef.value) return
  const valid = await formRef.value.validate().catch(() => false)
  if (!valid) return

  submitting.value = true
  try {
    const res = await createReservation({
      gym_id: props.labId,
      equipment_id: props.equipmentId || undefined,
      date: form.date,
      start_time: form.start_time,
      end_time: form.end_time,
      remark: form.remark || undefined
    })
    if (res.code === 200) {
      ElMessage.success('预约提交成功')
      internalVisible.value = false
    } else {
      ElMessage.error(res.message || '预约失败')
    }
  } catch (e) {
    ElMessage.error('网络异常，请稍后重试')
  } finally {
    submitting.value = false
  }
}
</script>
