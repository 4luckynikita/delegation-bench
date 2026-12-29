// The shell supplies React, useQuery and api. The query cache survives navigation.
function Progress({jobId}) {
  const query = useQuery({
    queryKey: ["progress"],
    queryFn: () => api.status(jobId),
    refetchInterval: 100,
  });
  const job = query.data;
  return <output>{job ? job.percent + "%" : "Loading"}</output>;
}
