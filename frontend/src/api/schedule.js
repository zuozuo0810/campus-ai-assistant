import request from '@/utils/request'

export function getSchedulePageList(params) {
  return request({
    url: '/api/schedules',
    method: 'get',
    params
  })
}

export function createSchedule(data) {
  return request({
    url: '/api/schedules',
    method: 'post',
    data
  })
}

export function updateSchedule(id, data) {
  return request({
    url: `/api/schedules/${id}`,
    method: 'put',
    data
  })
}

export function deleteSchedule(id) {
  return request({
    url: `/api/schedules/${id}`,
    method: 'delete'
  })
}
