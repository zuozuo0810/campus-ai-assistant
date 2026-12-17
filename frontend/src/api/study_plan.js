import request from '@/utils/request'

export function getStudyPlanPageList(params) {
  return request({
    url: '/api/study_plans',
    method: 'get',
    params
  })
}

export function createStudyPlan(data) {
  return request({
    url: '/api/study_plans',
    method: 'post',
    data
  })
}

export function updateStudyPlan(id, data) {
  return request({
    url: `/api/study_plans/${id}`,
    method: 'put',
    data
  })
}

export function deleteStudyPlan(id) {
  return request({
    url: `/api/study_plans/${id}`,
    method: 'delete'
  })
}
